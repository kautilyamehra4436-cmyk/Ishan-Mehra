"""Small deterministic task lifecycle state machine."""
from __future__ import annotations

from .contracts import TaskRecord, TaskStatus


_ALLOWED_TRANSITIONS = {
    TaskStatus.PROPOSED: {TaskStatus.POLICY_CHECKED, TaskStatus.BLOCKED},
    TaskStatus.POLICY_CHECKED: {TaskStatus.RUNNING, TaskStatus.BLOCKED},
    TaskStatus.RUNNING: {TaskStatus.VERIFYING, TaskStatus.FAIL, TaskStatus.BLOCKED},
    TaskStatus.VERIFYING: {TaskStatus.PASS, TaskStatus.FAIL, TaskStatus.NOT_TESTED},
    TaskStatus.PASS: set(),
    TaskStatus.FAIL: set(),
    TaskStatus.BLOCKED: set(),
    TaskStatus.NOT_TESTED: set(),
}


class TaskOrchestrator:
    """Manage task records without performing external side effects."""

    def create(self, task_id: str, action: str, *, owner: str = "ROOT_OWNER") -> TaskRecord:
        for name, value in (("task_id", task_id), ("action", action), ("owner", owner)):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")
        return TaskRecord(task_id=task_id.strip(), action=action.strip(),
                          owner=owner.strip())

    def transition(
        self,
        task: TaskRecord,
        new_status: TaskStatus,
        *,
        evidence: str | None = None,
    ) -> TaskRecord:
        if not isinstance(task, TaskRecord):
            raise TypeError("task must be a TaskRecord")
        if not isinstance(task.status, TaskStatus):
            raise ValueError("task has an invalid current status")
        for name, value in (("task_id", task.task_id), ("action", task.action), ("owner", task.owner)):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"task {name} must be a non-empty string")
        if not isinstance(task.details, dict):
            raise ValueError("task details must be a dictionary")
        if not isinstance(task.verification_evidence, list) or any(
            not isinstance(item, str) or not item.strip()
            for item in task.verification_evidence
        ):
            raise ValueError("task verification evidence must be a list of non-empty strings")
        if not isinstance(new_status, TaskStatus):
            raise ValueError("new_status must be a TaskStatus")
        if evidence is not None and (not isinstance(evidence, str) or not evidence.strip()):
            raise ValueError("evidence must be a non-empty string when provided")
        allowed = _ALLOWED_TRANSITIONS.get(task.status, set())
        if new_status not in allowed:
            raise ValueError(f"Illegal task transition: {task.status.value} -> {new_status.value}")
        if new_status in {TaskStatus.PASS, TaskStatus.FAIL, TaskStatus.BLOCKED, TaskStatus.NOT_TESTED} and not evidence:
            raise ValueError("terminal verification status requires evidence")
        task.status = new_status
        if evidence is not None:
            task.verification_evidence.append(evidence.strip())
        return task
