from dataclasses import replace

import pytest

from ishan_mehra.omega_control import AuditRecorder, Decision, PolicyEngine, TaskOrchestrator, TaskStatus

REPO = "kautilyamehra4436-cmyk/Ishan-Mehra"


def test_policy_allows_scoped_low_risk_repository_actions():
    engine = PolicyEngine(allowed_repositories={REPO})
    assert engine.evaluate("read_repository", payload={"repository": REPO}).decision is Decision.ALLOW
    assert engine.evaluate("create_isolated_branch", payload={"repository": REPO, "branch": "omega/security-test"}).decision is Decision.ALLOW
    assert engine.evaluate("merge_pull_request", payload={"repository": REPO, "branch": "release/main"}).decision is Decision.APPROVAL_REQUIRED


def test_policy_denies_out_of_scope_repository_and_unconfigured_scope():
    engine = PolicyEngine(allowed_repositories={REPO})
    assert engine.evaluate("read_repository", payload={"repository": "attacker/other"}).decision is Decision.DENY
    assert PolicyEngine().evaluate("read_repository", payload={"repository": REPO}).decision is Decision.DENY


def test_policy_denies_non_omega_isolated_branch_and_bad_branch_refs():
    engine = PolicyEngine(allowed_repositories={REPO})
    assert engine.evaluate("create_isolated_branch", payload={"repository": REPO, "branch": "main"}).decision is Decision.DENY
    assert engine.evaluate("create_isolated_branch", payload={"repository": REPO, "branch": "omega/../main"}).decision is Decision.DENY


def test_policy_denies_unknown_action():
    assert PolicyEngine().evaluate("run_shell_command").decision is Decision.DENY


def test_policy_requires_verified_exact_payload_approval():
    accepted = ("valid-token", "deploy", "sha256:approved-payload")
    verifier = lambda token, action, digest: (token, action, digest) == accepted
    engine = PolicyEngine(approval_verifier=verifier)
    assert engine.evaluate("deploy").decision is Decision.APPROVAL_REQUIRED
    assert engine.evaluate("deploy", approval_token="valid-token", payload_digest="sha256:approved-payload").decision is Decision.ALLOW
    assert engine.evaluate("deploy", approval_token="valid-token", payload_digest="sha256:changed-payload").decision is Decision.APPROVAL_REQUIRED


def test_task_lifecycle_rejects_skipped_transition():
    orchestrator = TaskOrchestrator()
    task = orchestrator.create("T-1", "research")
    with pytest.raises(ValueError):
        orchestrator.transition(task, TaskStatus.PASS)


def test_task_lifecycle_records_verification_evidence():
    orchestrator = TaskOrchestrator()
    task = orchestrator.create("T-2", "run_tests")
    orchestrator.transition(task, TaskStatus.POLICY_CHECKED)
    orchestrator.transition(task, TaskStatus.RUNNING)
    orchestrator.transition(task, TaskStatus.VERIFYING)
    orchestrator.transition(task, TaskStatus.PASS, evidence="pytest: 5 passed")
    assert task.status is TaskStatus.PASS
    assert task.verification_evidence == ["pytest: 5 passed"]


def test_audit_chain_verifies_and_detects_tampering():
    recorder = AuditRecorder()
    recorder.append(task_id="T-3", actor="OMEGA", action="read_repository", decision="ALLOW", reason="allowlisted")
    recorder.append(task_id="T-3", actor="OMEGA", action="run_tests", decision="ALLOW", reason="allowlisted")
    assert recorder.verify()
    recorder._events[0] = replace(recorder._events[0], reason="tampered")
    assert not recorder.verify()
