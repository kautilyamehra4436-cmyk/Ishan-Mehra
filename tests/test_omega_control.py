from dataclasses import replace

import pytest

from ishan_mehra.omega_control import (
    AuditRecorder,
    Decision,
    PolicyEngine,
    TaskOrchestrator,
    TaskStatus,
)


def test_policy_allows_only_explicit_low_risk_allowlist():
    engine = PolicyEngine()
    assert engine.evaluate("read_repository").decision is Decision.ALLOW
    assert engine.evaluate("create_isolated_branch").decision is Decision.ALLOW
    assert engine.evaluate("merge_pull_request").decision is Decision.APPROVAL_REQUIRED


def test_policy_denies_unknown_action():
    result = PolicyEngine().evaluate("run_shell_command")
    assert result.decision is Decision.DENY


def test_policy_requires_owner_approval_for_consequential_action():
    engine = PolicyEngine()
    assert engine.evaluate("deploy").decision is Decision.APPROVAL_REQUIRED
    assert engine.evaluate("deploy", owner_approved=True).decision is Decision.ALLOW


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
    recorder.append(
        task_id="T-3",
        actor="OMEGA",
        action="read_repository",
        decision="ALLOW",
        reason="allowlisted",
    )
    recorder.append(
        task_id="T-3",
        actor="OMEGA",
        action="run_tests",
        decision="ALLOW",
        reason="allowlisted",
    )
    assert recorder.verify()

    recorder._events[0] = replace(recorder._events[0], reason="tampered")
    assert not recorder.verify()
