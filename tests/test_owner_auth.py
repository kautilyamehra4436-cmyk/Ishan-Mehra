from datetime import datetime, timedelta, timezone

import pytest

from ishan_mehra.owner_auth import OwnerAuthenticator


def test_password_is_hashed_and_session_token_is_not_persisted(tmp_path):
    path = tmp_path / "auth.sqlite"
    auth = OwnerAuthenticator(path, iterations=100_000)
    auth.register_owner("owner", "correct-horse-battery")
    session = auth.authenticate("owner", "correct-horse-battery")
    assert session is not None
    assert session.owner_id == "owner"
    assert auth.verify_session(session.token) == "owner"
    auth.close()

    import sqlite3
    db = sqlite3.connect(path)
    rows = db.execute("SELECT salt,password_hash FROM owner_credentials").fetchone()
    assert b"correct-horse-battery" not in rows[0]
    assert b"correct-horse-battery" not in rows[1]
    db.close()


def test_wrong_password_fails_and_lockout_is_enforced(tmp_path):
    auth = OwnerAuthenticator(
        tmp_path / "auth.sqlite", iterations=100_000,
        max_failed_attempts=2, lockout_seconds=30,
    )
    auth.register_owner("owner", "correct-horse-battery")
    now = datetime.now(timezone.utc)
    assert auth.authenticate("owner", "incorrect-password", now=now) is None
    assert auth.authenticate("owner", "incorrect-password", now=now + timedelta(seconds=1)) is None
    assert auth.authenticate("owner", "correct-horse-battery", now=now + timedelta(seconds=2)) is None
    auth.close()


def test_session_expires_and_can_be_revoked(tmp_path):
    auth = OwnerAuthenticator(tmp_path / "auth.sqlite", iterations=100_000, session_ttl_seconds=60)
    auth.register_owner("owner", "correct-horse-battery")
    now = datetime.now(timezone.utc)
    session = auth.authenticate("owner", "correct-horse-battery", now=now)
    assert session is not None
    assert auth.verify_session(session.token, now=now + timedelta(seconds=59)) == "owner"
    assert auth.verify_session(session.token, now=now + timedelta(seconds=60)) is None

    second = auth.authenticate("owner", "correct-horse-battery", now=now)
    assert second is not None
    assert auth.revoke_session(second.token) is True
    assert auth.verify_session(second.token) is None
    auth.close()


def test_unknown_owner_and_short_password_rejected(tmp_path):
    auth = OwnerAuthenticator(tmp_path / "auth.sqlite", iterations=100_000)
    with pytest.raises(ValueError):
        auth.register_owner("owner", "short")
    assert auth.authenticate("missing", "some-password") is None
    auth.close()


def test_owner_registration_cannot_be_overwritten(tmp_path):
    auth = OwnerAuthenticator(tmp_path / "auth.sqlite", iterations=100_000)
    auth.register_owner("owner", "correct-horse-battery")
    with pytest.raises(ValueError):
        auth.register_owner("owner", "attacker-password")
    auth.close()


def test_password_record_persists_but_sessions_do_not_survive_restart(tmp_path):
    path = tmp_path / "auth.sqlite"
    first = OwnerAuthenticator(path, iterations=100_000)
    first.register_owner("owner", "correct-horse-battery")
    session = first.authenticate("owner", "correct-horse-battery")
    assert session is not None
    first.close()

    second = OwnerAuthenticator(path, iterations=100_000)
    assert second.verify_session(session.token) is None
    replacement = second.authenticate("owner", "correct-horse-battery")
    assert replacement is not None
    assert second.verify_session(replacement.token) == "owner"
    second.close()
