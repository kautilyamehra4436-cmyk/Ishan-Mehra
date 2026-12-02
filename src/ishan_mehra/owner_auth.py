"""Local owner authentication with password hashing and expiring sessions.

Security boundary: this protects the application workflow in one trusted process.
It is not a substitute for OS account security, a hardened remote identity provider,
or isolation from malicious code running inside the same Python process.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import secrets
import sqlite3
import time
from pathlib import Path


DEFAULT_ITERATIONS = 600_000
MIN_ITERATIONS = 100_000
DUMMY_SALT = b"ishan-mehra-dummy-salt"


def _utc(value: datetime | None = None) -> datetime:
    current = value or datetime.now(timezone.utc)
    if current.tzinfo is None:
        raise ValueError("datetime must be timezone-aware")
    return current.astimezone(timezone.utc)


@dataclass(frozen=True)
class OwnerSession:
    owner_id: str
    expires_at: str
    token: str = field(repr=False)


class OwnerAuthenticator:
    """Verify owner passwords and issue process-local, expiring bearer sessions."""

    def __init__(
        self,
        database: str | Path = ":memory:",
        *,
        session_ttl_seconds: int = 900,
        max_failed_attempts: int = 5,
        lockout_seconds: int = 300,
        iterations: int = DEFAULT_ITERATIONS,
    ):
        if not 60 <= session_ttl_seconds <= 86_400:
            raise ValueError("session_ttl_seconds must be between 60 and 86400")
        if not 1 <= max_failed_attempts <= 20:
            raise ValueError("max_failed_attempts must be between 1 and 20")
        if not 30 <= lockout_seconds <= 86_400:
            raise ValueError("lockout_seconds must be between 30 and 86400")
        if not MIN_ITERATIONS <= iterations <= 5_000_000:
            raise ValueError("iterations must be between 100000 and 5000000")
        self.session_ttl_seconds = session_ttl_seconds
        self.max_failed_attempts = max_failed_attempts
        self.lockout_seconds = lockout_seconds
        self.iterations = iterations
        self.db = sqlite3.connect(str(database), timeout=10)
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.execute("""
            CREATE TABLE IF NOT EXISTS owner_credentials (
                owner_id TEXT PRIMARY KEY,
                salt BLOB NOT NULL,
                password_hash BLOB NOT NULL,
                iterations INTEGER NOT NULL,
                failed_attempts INTEGER NOT NULL DEFAULT 0,
                locked_until REAL
            )
        """)
        self.db.commit()
        self._sessions: dict[str, tuple[str, float]] = {}

    @staticmethod
    def _owner_id(owner_id: str) -> str:
        if not isinstance(owner_id, str) or not owner_id.strip() or len(owner_id) > 128:
            raise ValueError("owner_id must be a non-empty string of at most 128 characters")
        return owner_id.strip()

    @staticmethod
    def _password(password: str) -> str:
        if not isinstance(password, str) or len(password) < 12 or len(password) > 1024:
            raise ValueError("password must be between 12 and 1024 characters")
        return password

    @staticmethod
    def _derive(password: str, salt: bytes, iterations: int) -> bytes:
        return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations, dklen=32)

    def register_owner(self, owner_id: str, password: str) -> None:
        """Create a credential record. The plaintext password is never persisted."""
        owner = self._owner_id(owner_id)
        secret = self._password(password)
        salt = secrets.token_bytes(16)
        digest = self._derive(secret, salt, self.iterations)
        try:
            with self.db:
                self.db.execute(
                    "INSERT INTO owner_credentials(owner_id,salt,password_hash,iterations) VALUES(?,?,?,?)",
                    (owner, salt, digest, self.iterations),
                )
        except sqlite3.IntegrityError as exc:
            raise ValueError("owner already registered") from exc

    def authenticate(self, owner_id: str, password: str, *, now: datetime | None = None) -> OwnerSession | None:
        """Return a short-lived session only after a constant-time password check."""
        owner = self._owner_id(owner_id)
        if not isinstance(password, str) or len(password) > 1024:
            return None
        current = _utc(now).timestamp()
        row = self.db.execute(
            "SELECT salt,password_hash,iterations,failed_attempts,locked_until "
            "FROM owner_credentials WHERE owner_id=?",
            (owner,),
        ).fetchone()

        if row is None:
            self._derive(password, DUMMY_SALT, self.iterations)
            return None

        salt, expected, rounds, failed, locked_until = row
        candidate = self._derive(password, bytes(salt), int(rounds))
        if locked_until is not None and current < float(locked_until):
            return None

        if not hmac.compare_digest(candidate, bytes(expected)):
            failed = int(failed) + 1
            lock_until = current + self.lockout_seconds if failed >= self.max_failed_attempts else None
            with self.db:
                self.db.execute(
                    "UPDATE owner_credentials SET failed_attempts=?,locked_until=? WHERE owner_id=?",
                    (failed, lock_until, owner),
                )
            return None

        with self.db:
            self.db.execute(
                "UPDATE owner_credentials SET failed_attempts=0,locked_until=NULL WHERE owner_id=?",
                (owner,),
            )

        token = secrets.token_urlsafe(32)
        expires = _utc(now) + timedelta(seconds=self.session_ttl_seconds)
        self._sessions[hashlib.sha256(token.encode("utf-8")).hexdigest()] = (owner, expires.timestamp())
        return OwnerSession(owner_id=owner, expires_at=expires.isoformat(), token=token)

    def verify_session(self, token: str, *, now: datetime | None = None) -> str | None:
        """Resolve a live session token to its owner; arbitrary owner_id strings are not accepted."""
        if not isinstance(token, str) or not token:
            return None
        key = hashlib.sha256(token.encode("utf-8")).hexdigest()
        record = self._sessions.get(key)
        if record is None:
            return None
        owner, expires = record
        if _utc(now).timestamp() >= expires:
            self._sessions.pop(key, None)
            return None
        return owner

    def revoke_session(self, token: str) -> bool:
        if not isinstance(token, str) or not token:
            return False
        key = hashlib.sha256(token.encode("utf-8")).hexdigest()
        return self._sessions.pop(key, None) is not None

    def close(self) -> None:
        self._sessions.clear()
        self.db.close()
