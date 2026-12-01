from datetime import datetime, timedelta, timezone

import pytest

from ishan_mehra.control_plane import ApprovalLedger


def test_unknown_action_denied_and_audited(tmp_path):
    ledger = ApprovalLedger(tmp_path / "ledger.sqlite")
    result = ledger.authorize(owner_id="owner-1", action="run_shell", payload={"cmd": "whoami"})
    assert result["authorized"] is False
    assert result["executed"] is False
    assert result["reason"] == "action_not_allowlisted"
    assert len(ledger.audit_events()) == 1
    ledger.close()


def test_financial_action_requires_exact_one_time_approval(tmp_path):
    ledger = ApprovalLedger(tmp_path / "ledger.sqlite")
    payload = {"amount": "10.00", "currency": "INR", "recipient": "merchant-1"}
    denied = ledger.authorize(owner_id="owner-1", action="payment", payload=payload)
    assert denied["authorized"] is False
    approval = ledger.grant(owner_id="owner-1", action="payment", payload=payload)
    allowed = ledger.authorize(
        owner_id="owner-1", action="payment", payload=payload,
        approval_id=approval.approval_id,
    )
    assert allowed["authorized"] is True
    assert allowed["executed"] is False
    replay = ledger.authorize(
        owner_id="owner-1", action="payment", payload=payload,
        approval_id=approval.approval_id,
    )
    assert replay["authorized"] is False
    assert replay["reason"] == "approval_already_used"
    ledger.close()


def test_approval_cannot_be_reused_for_different_payload_or_owner(tmp_path):
    ledger = ApprovalLedger(tmp_path / "ledger.sqlite")
    payload = {"amount": "100", "currency": "INR"}
    approval = ledger.grant(owner_id="owner-1", action="purchase", payload=payload)
    mismatch = ledger.authorize(
        owner_id="owner-1", action="purchase",
        payload={"amount": "1000", "currency": "INR"},
        approval_id=approval.approval_id,
    )
    assert mismatch["reason"] == "approval_scope_mismatch"
    wrong_owner = ledger.authorize(
        owner_id="owner-2", action="purchase", payload=payload,
        approval_id=approval.approval_id,
    )
    assert wrong_owner["reason"] == "approval_owner_mismatch"
    ledger.close()


def test_expired_and_revoked_approvals_are_rejected(tmp_path):
    ledger = ApprovalLedger(tmp_path / "ledger.sqlite")
    now = datetime(2026, 1, 1, tzinfo=timezone.utc)
    expired = ledger.grant(
        owner_id="owner", action="refund", payload={"id": "r1"},
        ttl_seconds=5, now=now,
    )
    result = ledger.authorize(
        owner_id="owner", action="refund", payload={"id": "r1"},
        approval_id=expired.approval_id, now=now + timedelta(seconds=6),
    )
    assert result["reason"] == "approval_expired"

    revoked = ledger.grant(owner_id="owner", action="send_email", payload={"to": "x"})
    assert ledger.revoke(revoked.approval_id) is True
    result = ledger.authorize(
        owner_id="owner", action="send_email", payload={"to": "x"},
        approval_id=revoked.approval_id,
    )
    assert result["reason"] == "approval_revoked"
    ledger.close()


def test_emergency_stop_overrides_low_risk_allowlist(tmp_path):
    ledger = ApprovalLedger(tmp_path / "ledger.sqlite")
    result = ledger.authorize(
        owner_id="owner", action="local_calculation",
        payload={"expression": "2+2"}, emergency_stop=True,
    )
    assert result["authorized"] is False
    assert result["reason"] == "emergency_stop_active"
    ledger.close()


def test_low_risk_allowlist_still_does_not_execute(tmp_path):
    ledger = ApprovalLedger(tmp_path / "ledger.sqlite")
    result = ledger.authorize(
        owner_id="owner", action="read_only_research", payload={"query": "AI safety"},
    )
    assert result["authorized"] is True
    assert result["executed"] is False
    ledger.close()


def test_invalid_approval_ttl_rejected(tmp_path):
    ledger = ApprovalLedger(tmp_path / "ledger.sqlite")
    with pytest.raises(ValueError):
        ledger.grant(owner_id="owner", action="payment", payload={}, ttl_seconds=99999)
    ledger.close()
