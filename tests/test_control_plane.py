from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

import pytest

from ishan_mehra.control_plane import ApprovalLedger
from ishan_mehra.owner_auth import OwnerAuthenticator


def setup_owner(tmp_path, owner_id="owner-1"):
    auth = OwnerAuthenticator(tmp_path / f"{owner_id}.auth.sqlite", iterations=100_000)
    auth.register_owner(owner_id, "correct-horse-battery")
    session = auth.authenticate(owner_id, "correct-horse-battery")
    assert session is not None
    ledger = ApprovalLedger(tmp_path / f"{owner_id}.ledger.sqlite", authenticator=auth)
    return auth, session, ledger


def test_unknown_action_denied_and_audited(tmp_path):
    auth, session, ledger = setup_owner(tmp_path)
    result = ledger.authorize(session_token=session.token, action="run_shell", payload={"cmd": "whoami"})
    assert result["authorized"] is False
    assert result["executed"] is False
    assert result["reason"] == "action_not_allowlisted"
    assert len(ledger.audit_events(session_token=session.token)) == 1
    ledger.close()
    auth.close()


def test_financial_action_requires_exact_one_time_approval(tmp_path):
    auth, session, ledger = setup_owner(tmp_path)
    payload = {"amount": "10.00", "currency": "INR", "recipient": "merchant-1"}
    denied = ledger.authorize(session_token=session.token, action="payment", payload=payload)
    assert denied["authorized"] is False
    approval = ledger.grant(session_token=session.token, action="payment", payload=payload)
    allowed = ledger.authorize(
        session_token=session.token, action="payment", payload=payload,
        approval_id=approval.approval_id,
    )
    assert allowed["authorized"] is True
    assert allowed["executed"] is False
    replay = ledger.authorize(
        session_token=session.token, action="payment", payload=payload,
        approval_id=approval.approval_id,
    )
    assert replay["authorized"] is False
    assert replay["reason"] == "approval_already_used"
    ledger.close()
    auth.close()


def test_approval_cannot_be_reused_for_different_payload_or_owner(tmp_path):
    auth_a, session_a, ledger = setup_owner(tmp_path, "owner-1")
    auth_a.register_owner("owner-2", "another-correct-battery")
    session_b = auth_a.authenticate("owner-2", "another-correct-battery")
    assert session_b is not None
    payload = {"amount": "100", "currency": "INR"}
    approval = ledger.grant(session_token=session_a.token, action="purchase", payload=payload)
    mismatch = ledger.authorize(
        session_token=session_a.token, action="purchase",
        payload={"amount": "1000", "currency": "INR"},
        approval_id=approval.approval_id,
    )
    assert mismatch["reason"] == "approval_scope_mismatch"
    wrong_owner = ledger.authorize(
        session_token=session_b.token, action="purchase", payload=payload,
        approval_id=approval.approval_id,
    )
    assert wrong_owner["reason"] == "approval_owner_mismatch"
    assert ledger.revoke(approval.approval_id, session_token=session_b.token) is False
    ledger.close()
    auth_a.close()


def test_expired_and_revoked_approvals_are_rejected(tmp_path):
    auth, session, ledger = setup_owner(tmp_path)
    now = datetime(2026, 1, 1, tzinfo=timezone.utc)
    # The session is valid at the supplied historical test time only when its
    # creation time is also fixed; use the current session for expiry of approval.
    now = datetime.now(timezone.utc)
    expired = ledger.grant(
        session_token=session.token, action="refund", payload={"id": "r1"},
        ttl_seconds=5, now=now,
    )
    result = ledger.authorize(
        session_token=session.token, action="refund", payload={"id": "r1"},
        approval_id=expired.approval_id, now=now + timedelta(seconds=6),
    )
    assert result["reason"] == "approval_expired"

    revoked = ledger.grant(session_token=session.token, action="send_email", payload={"to": "x"})
    assert ledger.revoke(revoked.approval_id, session_token=session.token) is True
    result = ledger.authorize(
        session_token=session.token, action="send_email", payload={"to": "x"},
        approval_id=revoked.approval_id,
    )
    assert result["reason"] == "approval_revoked"
    ledger.close()
    auth.close()


def test_emergency_stop_overrides_low_risk_allowlist(tmp_path):
    auth, session, ledger = setup_owner(tmp_path)
    result = ledger.authorize(
        session_token=session.token, action="local_calculation",
        payload={"expression": "2+2"}, emergency_stop=True,
    )
    assert result["authorized"] is False
    assert result["reason"] == "emergency_stop_active"
    ledger.close()
    auth.close()


def test_low_risk_allowlist_still_does_not_execute(tmp_path):
    auth, session, ledger = setup_owner(tmp_path)
    result = ledger.authorize(
        session_token=session.token, action="read_only_research", payload={"query": "AI safety"},
    )
    assert result["authorized"] is True
    assert result["executed"] is False
    ledger.close()
    auth.close()


def test_invalid_approval_ttl_rejected(tmp_path):
    auth, session, ledger = setup_owner(tmp_path)
    with pytest.raises(ValueError):
        ledger.grant(session_token=session.token, action="payment", payload={}, ttl_seconds=99999)
    ledger.close()
    auth.close()


def test_arbitrary_owner_id_cannot_authorize_or_grant(tmp_path):
    auth, session, ledger = setup_owner(tmp_path)
    denied = ledger.authorize(session_token="forged-session", action="read_only_research", payload={})
    assert denied["authorized"] is False
    assert denied["reason"] == "owner_authentication_required"
    with pytest.raises(TypeError):
        ledger.grant(owner_id="owner-1", action="payment", payload={})
    with pytest.raises(PermissionError):
        ledger.grant(session_token="forged-session", action="payment", payload={})
    ledger.close()
    auth.close()


def test_audit_log_is_owner_scoped(tmp_path):
    auth, session, ledger = setup_owner(tmp_path)
    ledger.authorize(session_token=session.token, action="read_only_research", payload={"q": "one"})
    assert len(ledger.audit_events(session_token=session.token)) == 1
    with pytest.raises(PermissionError):
        ledger.audit_events(session_token="invalid")
    ledger.close()
    auth.close()


def test_audit_hash_chain_detects_record_tampering(tmp_path):
    auth, session, ledger = setup_owner(tmp_path)
    ledger.authorize(
        session_token=session.token, action="read_only_research",
        payload={"query": "first"},
    )
    ledger.authorize(
        session_token=session.token, action="unknown_action",
        payload={"query": "second"},
    )
    assert ledger.verify_audit_chain(session_token=session.token) == {
        "valid": True, "checked_events": 2, "failed_event_id": None,
    }
    ledger.db.execute(
        "UPDATE action_audit SET reason='tampered' WHERE owner_id=?",
        ("owner-1",),
    )
    ledger.db.commit()
    result = ledger.verify_audit_chain(session_token=session.token)
    assert result["valid"] is False
    assert result["failed_event_id"] is not None
    ledger.close()
    auth.close()


def test_concurrent_replay_allows_exactly_one_approval_consumption(tmp_path):
    auth, session, ledger = setup_owner(tmp_path)
    payload = {"amount": "50.00", "currency": "INR"}
    approval = ledger.grant(session_token=session.token, action="payment", payload=payload)
    ledger.close()

    def attempt():
        connection = ApprovalLedger(tmp_path / "owner-1.ledger.sqlite", authenticator=auth)
        try:
            return connection.authorize(
                session_token=session.token, action="payment",
                payload=payload, approval_id=approval.approval_id,
            )
        finally:
            connection.close()

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: attempt(), range(2)))
    assert sum(1 for item in results if item["authorized"]) == 1
    assert sum(1 for item in results if not item["authorized"]) == 1

    verifier = ApprovalLedger(tmp_path / "owner-1.ledger.sqlite", authenticator=auth)
    assert verifier.verify_audit_chain(session_token=session.token)["valid"] is True
    verifier.close()
    auth.close()


def test_legacy_audit_schema_migrates_to_verifiable_chain(tmp_path):
    import sqlite3
    from uuid import uuid4

    auth = OwnerAuthenticator(tmp_path / "auth.sqlite", iterations=100_000)
    auth.register_owner("owner-1", "correct-horse-battery")
    session = auth.authenticate("owner-1", "correct-horse-battery")
    assert session is not None
    path = tmp_path / "legacy.sqlite"
    db = sqlite3.connect(path)
    db.execute("""
        CREATE TABLE action_audit (
            event_id TEXT PRIMARY KEY,
            owner_id TEXT NOT NULL,
            action TEXT NOT NULL,
            payload_digest TEXT NOT NULL,
            authorized INTEGER NOT NULL,
            reason TEXT NOT NULL,
            approval_id TEXT,
            created_at TEXT NOT NULL
        )
    """)
    db.execute(
        "INSERT INTO action_audit VALUES(?,?,?,?,?,?,?,?)",
        (str(uuid4()), "owner-1", "read_only_research", "a" * 64,
         1, "legacy-event", None, datetime.now(timezone.utc).isoformat()),
    )
    db.commit()
    db.close()

    ledger = ApprovalLedger(path, authenticator=auth)
    result = ledger.verify_audit_chain(session_token=session.token)
    assert result == {"valid": True, "checked_events": 1, "failed_event_id": None}
    ledger.close()
    auth.close()
