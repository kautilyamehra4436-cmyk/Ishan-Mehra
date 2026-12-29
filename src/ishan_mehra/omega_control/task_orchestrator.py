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
        if not task_id or not task_id.strip():
            raise ValueError("task_id must be a non-empty string")
        if not action or not action.strip():
            raise ValueError("action must be a non-empty string")
        return TaskRecord(task_id=task_id, action=action, owner=owner)

    def transition(
        self,
        task: TaskRecord,
        new_status: TaskStatus,
        *,
        evidence: str | None = None,
    ) -> TaskRecord:
        allowed = _ALLOWED_TRANSITIONS.get(task.status, set())
        if new_status not in allowed:
            raise ValueError(
                f"Illegal task transition: {task.status.value} -> {new_status.value}"
            )
        task.status = new_status
        if evidence:
            task.verification_evidence.append(evidence)
        return task
