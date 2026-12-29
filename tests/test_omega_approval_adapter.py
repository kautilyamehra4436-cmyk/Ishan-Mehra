import pytest

from ishan_mehra.control_plane import ApprovalLedger
from ishan_mehra.omega_control import ApprovalLedgerAdapter, Decision, PolicyEngine

OWNER = "ROOT_OWNER"
REPO = "kautilyamehra4436-cmyk/Ishan-Mehra"


class TestAuthenticator:
    """Test double only; not a production identity provider."""
    def authenticate(self, context):
        return context if isinstance(context, str) else None


def _adapter(*, owner=OWNER, policy_engine=None, authenticator=None):
    ledger = ApprovalLedger()
    return ledger, ApprovalLedgerAdapter(
        ledger, owner_id=owner, authenticator=authenticator or TestAuthenticator(),
        policy_engine=policy_engine or PolicyEngine(allowed_repositories={REPO}),
    )


def _repo_payload(branch="omega/test"):
    return {"repository": REPO, "branch": branch, "commit": "abc123"}


def test_adapter_accepts_exact_authenticated_owner_approval_once():
    ledger, adapter = _adapter()
    payload = _repo_payload()
    approval = adapter.grant_approval(owner_context=OWNER, action="merge_pull_request", payload=payload)
    result = adapter.evaluate("merge_pull_request", payload=payload,
        approval_token=approval.approval_id, owner_context=OWNER)
    assert result.decision is Decision.ALLOW
    assert ledger.audit_events()[0]["reason"] == "approved_once_for_exact_action"
    assert ledger.audit_events()[0]["authorized"] == 1


def test_adapter_rejects_missing_or_wrong_owner_authentication():
    ledger, adapter = _adapter()
    payload = _repo_payload()
    with pytest.raises(PermissionError):
        adapter.grant_approval(owner_context="NOT_OWNER", action="deploy", payload=payload)
    approval = adapter.grant_approval(owner_context=OWNER, action="deploy", payload=payload)
    result = adapter.evaluate("deploy", payload=payload, approval_token=approval.approval_id,
                              owner_context="NOT_OWNER")
    assert result.decision is Decision.APPROVAL_REQUIRED


def test_adapter_rejects_changed_payload_without_consuming_valid_approval():
    ledger, adapter = _adapter()
    approved_payload = _repo_payload()
    approval = adapter.grant_approval(owner_context=OWNER, action="merge_pull_request",
                                      payload=approved_payload)
    changed = adapter.evaluate("merge_pull_request",
        payload={**approved_payload, "commit": "different"},
        approval_token=approval.approval_id, owner_context=OWNER)
    assert changed.decision is Decision.APPROVAL_REQUIRED
    exact = adapter.evaluate("merge_pull_request", payload=approved_payload,
        approval_token=approval.approval_id, owner_context=OWNER)
    assert exact.decision is Decision.ALLOW


def test_adapter_blocks_reuse_of_one_time_approval():
    ledger, adapter = _adapter()
    payload = {"target": "staging"}
    approval = adapter.grant_approval(owner_context=OWNER, action="deploy", payload=payload)
    first = adapter.evaluate("deploy", payload=payload, approval_token=approval.approval_id,
                             owner_context=OWNER)
    second = adapter.evaluate("deploy", payload=payload, approval_token=approval.approval_id,
                              owner_context=OWNER)
    assert first.decision is Decision.ALLOW
    assert second.decision is Decision.APPROVAL_REQUIRED


def test_adapter_blocks_revoked_approval():
    ledger, adapter = _adapter()
    payload = {"target": "production"}
    approval = adapter.grant_approval(owner_context=OWNER, action="deploy", payload=payload)
    assert ledger.revoke(approval.approval_id)
    assert adapter.evaluate("deploy", payload=payload, approval_token=approval.approval_id,
                            owner_context=OWNER).decision is Decision.APPROVAL_REQUIRED


def test_adapter_fails_closed_for_unknown_actions_and_emergency_stop():
    ledger, adapter = _adapter()
    assert adapter.evaluate("run_shell_command", payload={}).decision is Decision.DENY
    assert adapter.evaluate("read_repository", payload={"repository": REPO},
                            emergency_stop=True).decision is Decision.DENY


def test_adapter_requires_approval_for_tri_core_sensitive_actions():
    ledger, adapter = _adapter()
    for action in ("create_draft_pull_request", "write_existing_branch", "merge_pull_request",
                   "deploy", "change_policy", "change_identity_or_credentials",
                   "financial_action", "delete_or_overwrite"):
        payload = _repo_payload() if action in {
            "create_draft_pull_request", "write_existing_branch", "merge_pull_request"
        } else {"scope": "test"}
        assert adapter.evaluate(action, payload=payload).decision is Decision.APPROVAL_REQUIRED


def test_adapter_uses_injected_policy_engine_configuration():
    ledger = ApprovalLedger()
    adapter = ApprovalLedgerAdapter(ledger, owner_id=OWNER, authenticator=TestAuthenticator(),
        policy_engine=PolicyEngine(allowed_repositories={"other/repo"}))
    assert adapter.evaluate("read_repository", payload={"repository": REPO}).decision is Decision.DENY
    assert adapter.evaluate("read_repository", payload={"repository": "other/repo"}).decision is Decision.ALLOW


def test_adapter_without_authenticator_cannot_grant_or_consume_approval():
    ledger = ApprovalLedger()
    adapter = ApprovalLedgerAdapter(ledger, owner_id=OWNER, policy_engine=PolicyEngine())
    with pytest.raises(PermissionError):
        adapter.grant_approval(owner_context=OWNER, action="deploy", payload={"target": "prod"})
    approval = ledger.grant(owner_id=OWNER, action="deploy", payload={"target": "prod"})
    assert adapter.evaluate("deploy", payload={"target": "prod"},
        approval_token=approval.approval_id, owner_context=OWNER).decision is Decision.APPROVAL_REQUIRED


def test_adapter_rejects_non_finite_payload_before_grant_or_evaluation():
    ledger, adapter = _adapter()
    payload = {"amount": float("nan")}
    with pytest.raises(ValueError):
        adapter.grant_approval(owner_context=OWNER, action="deploy", payload=payload)
    assert adapter.evaluate("deploy", payload=payload, owner_context=OWNER).decision is Decision.DENY
    assert ledger.audit_events() == []


def test_adapter_rejects_invalid_action_and_non_string_authenticator_identity():
    class InvalidAuthenticator:
        def authenticate(self, context):
            return 123

    ledger = ApprovalLedger()
    adapter = ApprovalLedgerAdapter(ledger, owner_id=OWNER,
        authenticator=InvalidAuthenticator(), policy_engine=PolicyEngine())
    with pytest.raises(PermissionError):
        adapter.grant_approval(owner_context=object(), action="deploy", payload={})
    assert adapter.evaluate("deploy", payload={}, owner_context=object()).decision is Decision.APPROVAL_REQUIRED
    assert adapter.evaluate("", payload={}).decision is Decision.DENY


def test_adapter_does_not_treat_truthy_emergency_stop_as_boolean_true():
    ledger, adapter = _adapter()
    # Non-boolean truthy values are not silently interpreted as an emergency stop.
    assert adapter.evaluate("read_repository", payload={"repository": REPO},
                            emergency_stop="yes").decision is Decision.DENY
