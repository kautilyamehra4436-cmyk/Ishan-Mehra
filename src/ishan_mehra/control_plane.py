"""Owner-controlled approval ledger and append-only action audit.

Authorization requires a live session issued by OwnerAuthenticator. This module
authorizes requests only; it never executes payments, network requests, shell
commands, or messages.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import hashlib
import json
import sqlite3
import uuid
from pathlib import Path
from typing import Any

from .owner_auth import OwnerAuthenticator


FINANCIAL_ACTIONS = {
    "payment", "purchase", "transfer", "investment", "refund",
    "subscription", "fee_payment", "withdrawal",
}
CONSEQUENTIAL_ACTIONS = FINANCIAL_ACTIONS | {
    "send_email", "send_message", "publish_post", "create_contract",
    "change_account_settings", "delete_remote_data",
}
LOW_RISK_ACTIONS = {"local_calculation", "local_markdown_report", "read_only_research"}


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _iso(value: datetime) -> str:
    if value.tzinfo is None:
        raise ValueError("datetime must be timezone-aware")
    return value.astimezone(timezone.utc).isoformat()


def _payload_digest(payload: dict[str, Any]) -> str:
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class Approval:
    approval_id: str
    owner_id: str
    action: str
    payload_digest: str
    expires_at: str


class ApprovalLedger:
    """SQLite-backed, one-use, exact-action approval ledger."""

    def __init__(
        self,
        database: str | Path = ":memory:",
        *,
        authenticator: OwnerAuthenticator,
    ):
        if not isinstance(authenticator, OwnerAuthenticator):
            raise TypeError("a configured OwnerAuthenticator is required")
        self.authenticator = authenticator
        self.db = sqlite3.connect(str(database), timeout=10)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys = ON")
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS approvals (
                approval_id TEXT PRIMARY KEY,
                owner_id TEXT NOT NULL,
                action TEXT NOT NULL,
                payload_digest TEXT NOT NULL,
                created_at TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                used_at TEXT,
                revoked_at TEXT
            );
            CREATE TABLE IF NOT EXISTS action_audit (
                event_id TEXT PRIMARY KEY,
                owner_id TEXT NOT NULL,
                action TEXT NOT NULL,
                payload_digest TEXT NOT NULL,
                authorized INTEGER NOT NULL,
                reason TEXT NOT NULL,
                approval_id TEXT,
                created_at TEXT NOT NULL,
                previous_hash TEXT NOT NULL DEFAULT 'GENESIS',
                event_hash TEXT NOT NULL DEFAULT ''
            );
        """)
        columns = {row["name"] for row in self.db.execute("PRAGMA table_info(action_audit)")}
        legacy_schema = "previous_hash" not in columns or "event_hash" not in columns
        if "previous_hash" not in columns:
            self.db.execute("ALTER TABLE action_audit ADD COLUMN previous_hash TEXT NOT NULL DEFAULT 'GENESIS'")
        if "event_hash" not in columns:
            self.db.execute("ALTER TABLE action_audit ADD COLUMN event_hash TEXT NOT NULL DEFAULT ''")
        if legacy_schema:
            self._backfill_legacy_audit_chain()
        self.db.commit()

    @staticmethod
    def _audit_digest(event: dict[str, Any]) -> str:
        encoded = json.dumps(event, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
        return hashlib.sha256(encoded.encode("utf-8")).hexdigest()

    def _backfill_legacy_audit_chain(self) -> None:
        # Migration establishes a new detectable chain; it cannot prove integrity
        # of records written before the chain existed.
        owners = self.db.execute("SELECT DISTINCT owner_id FROM action_audit").fetchall()
        for owner_row in owners:
            owner_id = owner_row["owner_id"]
            previous_hash = "GENESIS"
            rows = self.db.execute(
                "SELECT rowid,* FROM action_audit WHERE owner_id=? ORDER BY rowid",
                (owner_id,),
            ).fetchall()
            for row in rows:
                event = {
                    "event_id": row["event_id"], "owner_id": row["owner_id"],
                    "action": row["action"], "payload_digest": row["payload_digest"],
                    "authorized": int(row["authorized"]), "reason": row["reason"],
                    "approval_id": row["approval_id"], "created_at": row["created_at"],
                    "previous_hash": previous_hash,
                }
                event_hash = self._audit_digest(event)
                self.db.execute(
                    "UPDATE action_audit SET previous_hash=?,event_hash=? WHERE event_id=?",
                    (previous_hash, event_hash, row["event_id"]),
                )
                previous_hash = event_hash

    def _append_audit_event(
        self, *, owner_id: str, action: str, payload_digest: str,
        authorized: bool, reason: str, approval_id: str | None, created_at: str,
    ) -> None:
        previous = self.db.execute(
            "SELECT event_hash FROM action_audit WHERE owner_id=? ORDER BY rowid DESC LIMIT 1",
            (owner_id,),
        ).fetchone()
        previous_hash = previous["event_hash"] if previous and previous["event_hash"] else "GENESIS"
        event_id = str(uuid.uuid4())
        event = {
            "event_id": event_id, "owner_id": owner_id, "action": action,
            "payload_digest": payload_digest, "authorized": int(authorized),
            "reason": reason, "approval_id": approval_id, "created_at": created_at,
            "previous_hash": previous_hash,
        }
        event_hash = self._audit_digest(event)
        self.db.execute(
            """INSERT INTO action_audit
            (event_id,owner_id,action,payload_digest,authorized,reason,approval_id,
             created_at,previous_hash,event_hash)
            VALUES(?,?,?,?,?,?,?,?,?,?)""",
            (event_id, owner_id, action, payload_digest, int(authorized), reason,
             approval_id, created_at, previous_hash, event_hash),
        )

    def _owner(self, session_token: str | None, *, now: datetime | None = None) -> str | None:
        return self.authenticator.verify_session(session_token or "", now=now)

    def grant(
        self, *, session_token: str, action: str, payload: dict[str, Any],
        ttl_seconds: int = 300, now: datetime | None = None,
    ) -> Approval:
        """Record owner approval for one exact action and payload."""
        current = now or _utcnow()
        if current.tzinfo is None:
            raise ValueError("now must be timezone-aware")
        owner_id = self._owner(session_token, now=current)
        if owner_id is None:
            raise PermissionError("a valid authenticated owner session is required")
        if not action or not action.strip():
            raise ValueError("action required")
        if not isinstance(payload, dict):
            raise TypeError("payload must be a dict")
        if not isinstance(ttl_seconds, int) or isinstance(ttl_seconds, bool) or not 1 <= ttl_seconds <= 3600:
            raise ValueError("ttl_seconds must be between 1 and 3600")
        approval = Approval(
            approval_id=str(uuid.uuid4()),
            owner_id=owner_id,
            action=action.strip(),
            payload_digest=_payload_digest(payload),
            expires_at=_iso(current + timedelta(seconds=ttl_seconds)),
        )
        self.db.execute(
            """INSERT INTO approvals
            (approval_id, owner_id, action, payload_digest, created_at, expires_at)
            VALUES (?, ?, ?, ?, ?, ?)""",
            (approval.approval_id, approval.owner_id, approval.action,
             approval.payload_digest, _iso(current), approval.expires_at),
        )
        self.db.commit()
        return approval

    def revoke(
        self, approval_id: str, *, session_token: str, now: datetime | None = None,
    ) -> bool:
        current = now or _utcnow()
        if current.tzinfo is None:
            raise ValueError("now must be timezone-aware")
        owner_id = self._owner(session_token, now=current)
        if owner_id is None:
            return False
        cur = self.db.execute(
            """UPDATE approvals SET revoked_at=?
            WHERE approval_id=? AND owner_id=? AND used_at IS NULL AND revoked_at IS NULL""",
            (_iso(current), approval_id, owner_id),
        )
        self.db.commit()
        return cur.rowcount == 1

    def authorize(
        self, *, session_token: str | None, action: str, payload: dict[str, Any],
        approval_id: str | None = None, emergency_stop: bool = False,
        now: datetime | None = None,
    ) -> dict[str, Any]:
        """Authorize and audit a request; never performs the requested action."""
        current = now or _utcnow()
        if current.tzinfo is None:
            raise ValueError("now must be timezone-aware")
        digest = _payload_digest(payload)
        self.db.execute("BEGIN IMMEDIATE")
        owner_id = self._owner(session_token, now=current)
        reason = "denied_by_default"
        authorized = False

        if emergency_stop:
            reason = "emergency_stop_active"
        elif owner_id is None:
            owner_id = "UNAUTHENTICATED"
            reason = "owner_authentication_required"
        elif action in LOW_RISK_ACTIONS:
            authorized, reason = True, "allowlisted_low_risk"
        elif action not in CONSEQUENTIAL_ACTIONS:
            reason = "action_not_allowlisted"
        elif not approval_id:
            reason = "explicit_owner_approval_required"
        else:
            row = self.db.execute(
                "SELECT * FROM approvals WHERE approval_id=?",
                (approval_id,),
            ).fetchone()
            if row is None:
                reason = "approval_not_found"
            elif row["owner_id"] != owner_id:
                reason = "approval_owner_mismatch"
            elif row["action"] != action or row["payload_digest"] != digest:
                reason = "approval_scope_mismatch"
            elif row["revoked_at"] is not None:
                reason = "approval_revoked"
            elif row["used_at"] is not None:
                reason = "approval_already_used"
            elif current >= datetime.fromisoformat(row["expires_at"]):
                reason = "approval_expired"
            else:
                cur = self.db.execute(
                    """UPDATE approvals SET used_at=?
                    WHERE approval_id=? AND owner_id=? AND used_at IS NULL AND revoked_at IS NULL""",
                    (_iso(current), approval_id, owner_id),
                )
                if cur.rowcount == 1:
                    authorized, reason = True, "approved_once_for_exact_action"
                else:
                    reason = "approval_already_consumed"

        self._append_audit_event(
            owner_id=owner_id or "UNAUTHENTICATED",
            action=action,
            payload_digest=digest,
            authorized=authorized,
            reason=reason,
            approval_id=approval_id,
            created_at=_iso(current),
        )
        self.db.commit()
        return {
            "authorized": authorized,
            "executed": False,
            "reason": reason,
            "action": action,
            "approval_id": approval_id,
        }

    def audit_events(self, *, session_token: str, limit: int = 100) -> list[dict[str, Any]]:
        owner_id = self._owner(session_token)
        if owner_id is None:
            raise PermissionError("a valid authenticated owner session is required")
        if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 1000:
            raise ValueError("limit must be between 1 and 1000")
        rows = self.db.execute(
            """SELECT * FROM action_audit WHERE owner_id=?
            ORDER BY created_at DESC, rowid DESC LIMIT ?""",
            (owner_id, limit),
        ).fetchall()
        return [dict(row) for row in rows]

    def verify_audit_chain(self, *, session_token: str) -> dict[str, Any]:
        owner_id = self._owner(session_token)
        if owner_id is None:
            raise PermissionError("a valid authenticated owner session is required")
        rows = self.db.execute(
            "SELECT * FROM action_audit WHERE owner_id=? ORDER BY rowid",
            (owner_id,),
        ).fetchall()
        previous_hash = "GENESIS"
        for row in rows:
            event = {
                "event_id": row["event_id"], "owner_id": row["owner_id"],
                "action": row["action"], "payload_digest": row["payload_digest"],
                "authorized": int(row["authorized"]), "reason": row["reason"],
                "approval_id": row["approval_id"], "created_at": row["created_at"],
                "previous_hash": previous_hash,
            }
            expected = self._audit_digest(event)
            if row["previous_hash"] != previous_hash or row["event_hash"] != expected:
                return {
                    "valid": False, "checked_events": len(rows),
                    "failed_event_id": row["event_id"],
                }
            previous_hash = row["event_hash"]
        return {"valid": True, "checked_events": len(rows), "failed_event_id": None}

    def close(self) -> None:
        self.db.close()
