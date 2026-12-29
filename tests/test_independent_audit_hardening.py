"""Independent regression checks for the OMEGA control-kernel hardening pass."""
from dataclasses import replace
from datetime import datetime, timezone

import pytest

from ishan_mehra.control_plane import ApprovalLedger
from ishan_mehra.omega_control import AuditRecorder, TaskOrchestrator, TaskStatus, PolicyEngine, Decision
from ishan_mehra.omega_control.contracts import TaskRecord

REPO = "kautilyamehra4436-cmyk/Ishan-Mehra"


@pytest.mark.parametrize("payload", [
    None, [], (), "text", 0, False, float("nan"), float("inf"),
    {"x": float("nan")}, {"x": float("inf")}, {"x": float("-inf")},
    {"x": {1, 2}}, {"x": object()},
])
def test_ledger_rejects_non_dict_or_noncanonical_payloads(tmp_path, payload):
    ledger = ApprovalLedger(tmp_path / "ledger.sqlite")
    with pytest.raises((TypeError, ValueError)):
        ledger.grant(owner_id="owner", action="payment", payload=payload)
    with pytest.raises((TypeError, ValueError)):
        ledger.authorize(owner_id="owner", action="payment", payload=payload)
    assert ledger.audit_events() == []
    ledger.close()


@pytest.mark.parametrize("owner,action", [
    (None, "payment"), (1, "payment"), (" ", "payment"),
    ("owner", None), ("owner", 1), ("owner", " "),
])
def test_ledger_rejects_malformed_identity_and_action(tmp_path, owner, action):
    ledger = ApprovalLedger(tmp_path / "ledger.sqlite")
    with pytest.raises(ValueError):
        ledger.grant(owner_id=owner, action=action, payload={})
    with pytest.raises(ValueError):
        ledger.authorize(owner_id=owner, action=action, payload={})
    ledger.close()


@pytest.mark.parametrize("flag", [None, 0, 1, "false", "true", [], {}, 0.0])
def test_ledger_requires_literal_boolean_emergency_stop(tmp_path, flag):
    ledger = ApprovalLedger(tmp_path / "ledger.sqlite")
    with pytest.raises(ValueError):
        ledger.authorize(owner_id="owner", action="local_calculation",
                         payload={}, emergency_stop=flag)
    ledger.close()


@pytest.mark.parametrize("ttl", [True, False, 0, -1, 3601, 1.5, "30", None])
def test_ledger_rejects_invalid_ttl_types_and_bounds(tmp_path, ttl):
    ledger = ApprovalLedger(tmp_path / "ledger.sqlite")
    with pytest.raises(ValueError):
        ledger.grant(owner_id="owner", action="payment", payload={}, ttl_seconds=ttl)
    ledger.close()


@pytest.mark.parametrize("now", [None, "2026-01-01", 123, datetime(2026, 1, 1)])
def test_ledger_rejects_invalid_explicit_clock_values(tmp_path, now):
    ledger = ApprovalLedger(tmp_path / "ledger.sqlite")
    with pytest.raises(ValueError):
        ledger.grant(owner_id="owner", action="payment", payload={},
                     now=now)
    ledger.close()


@pytest.mark.parametrize("branch", [
    "@", "omega/@", "omega//x", "omega/../x", "omega/.hidden",
    "omega/name.lock", "omega/name.", "omega/name\\x", "omega/name?x",
    "omega/name@{1}", "omega/name~1", "omega/name^1", "omega/name x",
    "/omega/x", "omega/x/",
])
def test_policy_rejects_further_invalid_git_refs(branch):
    engine = PolicyEngine(allowed_repositories={REPO})
    result = engine.evaluate("create_isolated_branch",
        payload={"repository": REPO, "branch": branch})
    assert result.decision is Decision.DENY


@pytest.mark.parametrize("prefix", ["omega//", "omega/../", "../", "/omega/", "omega/.hidden/"])
def test_policy_rejects_malformed_branch_namespace(prefix):
    with pytest.raises(ValueError):
        PolicyEngine(branch_namespace_prefix=prefix)


def test_task_record_corruption_is_rejected_before_transition():
    cases = [
        replace(TaskRecord("T", "research"), task_id=" "),
        replace(TaskRecord("T", "research"), action=None),
        replace(TaskRecord("T", "research"), owner=" "),
        replace(TaskRecord("T", "research"), details=[]),
        replace(TaskRecord("T", "research"), verification_evidence=None),
        replace(TaskRecord("T", "research"), verification_evidence=[" "]),
    ]
    for task in cases:
        with pytest.raises(ValueError):
            TaskOrchestrator().transition(task, TaskStatus.POLICY_CHECKED)


def test_blocked_terminal_task_requires_evidence_and_keeps_state():
    orchestrator = TaskOrchestrator()
    task = orchestrator.create("T-blocked", "deploy")
    with pytest.raises(ValueError):
        orchestrator.transition(task, TaskStatus.BLOCKED)
    assert task.status is TaskStatus.PROPOSED
    orchestrator.transition(task, TaskStatus.BLOCKED, evidence="Owner approval missing")
    assert task.status is TaskStatus.BLOCKED


@pytest.mark.parametrize("field,value", [
    ("task_id", ""), ("actor", None), ("action", " "), ("decision", 1),
    ("reason", ""), ("previous_hash", "z" * 64), ("event_hash", "g" * 64),
])
def test_audit_verifier_rejects_malformed_event_fields(field, value):
    recorder = AuditRecorder()
    event = recorder.append(task_id="T", actor="OMEGA", action="read",
                            decision="ALLOW", reason="scoped")
    recorder._events[0] = replace(event, **{field: value})
    assert recorder.verify() is False


def test_audit_verifier_rejects_non_event_object():
    recorder = AuditRecorder()
    recorder._events.append(object())
    assert recorder.verify() is False


def test_ledger_rejects_boolean_audit_limit(tmp_path):
    ledger = ApprovalLedger(tmp_path / "ledger.sqlite")
    with pytest.raises(ValueError):
        ledger.audit_events(limit=True)
    ledger.close()
