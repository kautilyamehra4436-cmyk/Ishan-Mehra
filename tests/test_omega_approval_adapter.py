from ishan_mehra.control_plane import ApprovalLedger
from ishan_mehra.omega_control import ApprovalLedgerAdapter, Decision


OWNER = "ROOT_OWNER"


def _adapter():
    ledger = ApprovalLedger()
    return ledger, ApprovalLedgerAdapter(ledger, owner_id=OWNER)


def test_adapter_accepts_exact_owner_approval_once():
    ledger, adapter = _adapter()
    payload = {"branch": "omega/test", "commit": "abc123"}
    approval = ledger.grant(
        owner_id=OWNER,
        action="merge_pull_request",
        payload=payload,
    )

    result = adapter.evaluate(
        "merge_pull_request",
        payload=payload,
        approval_token=approval.approval_id,
    )
    assert result.decision is Decision.ALLOW
    assert ledger.audit_events()[0]["reason"] == "approved_once_for_exact_action"
    assert ledger.audit_events()[0]["authorized"] == 1


def test_adapter_rejects_changed_payload_without_consuming_valid_approval():
    ledger, adapter = _adapter()
    approved_payload = {"branch": "omega/test", "commit": "abc123"}
    approval = ledger.grant(
        owner_id=OWNER,
        action="deploy",
        payload=approved_payload,
    )

    changed = adapter.evaluate(
        "deploy",
        payload={"branch": "omega/test", "commit": "different"},
        approval_token=approval.approval_id,
    )
    assert changed.decision is Decision.APPROVAL_REQUIRED

    exact = adapter.evaluate(
        "deploy",
        payload=approved_payload,
        approval_token=approval.approval_id,
    )
    assert exact.decision is Decision.ALLOW


def test_adapter_blocks_reuse_of_one_time_approval():
    ledger, adapter = _adapter()
    payload = {"target": "staging"}
    approval = ledger.grant(
        owner_id=OWNER,
        action="deploy",
        payload=payload,
    )
    first = adapter.evaluate(
        "deploy", payload=payload, approval_token=approval.approval_id
    )
    second = adapter.evaluate(
        "deploy", payload=payload, approval_token=approval.approval_id
    )
    assert first.decision is Decision.ALLOW
    assert second.decision is Decision.APPROVAL_REQUIRED


def test_adapter_blocks_wrong_owner_and_revoked_approval():
    ledger = ApprovalLedger()
    payload = {"target": "production"}
    approval = ledger.grant(
        owner_id=OWNER,
        action="deploy",
        payload=payload,
    )
    wrong_owner = ApprovalLedgerAdapter(ledger, owner_id="NOT_OWNER")
    assert wrong_owner.evaluate(
        "deploy", payload=payload, approval_token=approval.approval_id
    ).decision is Decision.APPROVAL_REQUIRED

    revoked = ledger.grant(
        owner_id=OWNER,
        action="merge_pull_request",
        payload=payload,
    )
    assert ledger.revoke(revoked.approval_id)
    adapter = ApprovalLedgerAdapter(ledger, owner_id=OWNER)
    assert adapter.evaluate(
        "merge_pull_request", payload=payload, approval_token=revoked.approval_id
    ).decision is Decision.APPROVAL_REQUIRED


def test_adapter_fails_closed_for_unknown_actions_and_emergency_stop():
    ledger, adapter = _adapter()
    assert adapter.evaluate(
        "run_shell_command", payload={}
    ).decision is Decision.DENY
    assert adapter.evaluate(
        "read_repository", payload={}, emergency_stop=True
    ).decision is Decision.DENY


def test_adapter_requires_approval_for_tri_core_sensitive_actions():
    ledger, adapter = _adapter()
    for action in (
        "create_draft_pull_request",
        "write_existing_branch",
        "merge_pull_request",
        "deploy",
        "change_policy",
        "change_identity_or_credentials",
        "financial_action",
        "delete_or_overwrite",
    ):
        result = adapter.evaluate(action, payload={"scope": "test"})
        assert result.decision is Decision.APPROVAL_REQUIRED, action
