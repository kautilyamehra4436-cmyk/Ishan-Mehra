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
    auth_b = OwnerAuthenticator(tmp_path / "owner-2.auth.sqlite", iterations=100_000)
    auth_b.register_owner("owner-2", "another-correct-battery")
    session_b = auth_b.authenticate("owner-2", "another-correct-battery")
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
    auth_b.close()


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
