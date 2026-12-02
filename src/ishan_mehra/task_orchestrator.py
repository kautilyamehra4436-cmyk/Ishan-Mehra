"""Deterministic task orchestration with dependency ordering and approval gates.

This is an orchestration kernel, not an LLM, browser, or autonomous agent.
It executes only explicitly registered Python handlers. Dry-run is the default.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
import json
import sqlite3
import uuid
from pathlib import Path
from typing import Any, Callable, Mapping

from .control_plane import ApprovalLedger
from .core import RITA

Handler = Callable[[dict[str, Any]], Any]


@dataclass(frozen=True)
class Task:
    task_id: str
    action: str
    payload: dict[str, Any]
    depends_on: tuple[str, ...] = ()
    description: str = ""

    def __post_init__(self) -> None:
        if not isinstance(self.task_id, str) or not self.task_id.strip():
            raise ValueError("task_id required")
        if not isinstance(self.action, str) or not self.action.strip():
            raise ValueError("action required")
        if not isinstance(self.payload, dict):
            raise TypeError("payload must be a dictionary")
        if not isinstance(self.depends_on, tuple) or any(not isinstance(x, str) or not x for x in self.depends_on):
            raise ValueError("depends_on must be a tuple of task IDs")
        if self.task_id in self.depends_on:
            raise ValueError("task cannot depend on itself")


@dataclass(frozen=True)
class TaskPlan:
    owner_id: str
    objective: str
    tasks: tuple[Task, ...]
    plan_id: str = field(default_factory=lambda: str(uuid.uuid4()))

    def __post_init__(self) -> None:
        if not isinstance(self.owner_id, str) or not self.owner_id.strip() or not self.objective.strip():
            raise ValueError("owner_id and objective are required")
        if not self.tasks or any(not isinstance(t, Task) for t in self.tasks):
            raise ValueError("plan requires one or more Task objects")
        ids = [task.task_id for task in self.tasks]
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate task_id in plan")
        graph = {task.task_id: list(task.depends_on) for task in self.tasks}
        RITA.order(graph)


class TaskOrchestrator:
    """Plan, validate, dry-run and optionally execute registered task handlers."""

    def __init__(
        self,
        approval_ledger: ApprovalLedger,
        *,
        database: str | Path = ":memory:",
    ) -> None:
        if not isinstance(approval_ledger, ApprovalLedger):
            raise TypeError("ApprovalLedger required")
        self.approvals = approval_ledger
        self.handlers: dict[str, Handler] = {}
        self.db = sqlite3.connect(str(database), timeout=10)
        self.db.row_factory = sqlite3.Row
        self.db.execute("""
            CREATE TABLE IF NOT EXISTS task_events (
                event_id TEXT PRIMARY KEY,
                plan_id TEXT NOT NULL,
                owner_id TEXT NOT NULL,
                task_id TEXT NOT NULL,
                action TEXT NOT NULL,
                status TEXT NOT NULL,
                detail_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        self.db.commit()

    def register(self, action: str, handler: Handler) -> None:
        if not isinstance(action, str) or not action.strip():
            raise ValueError("action name required")
        if action in self.handlers:
            raise ValueError(f"handler already registered for {action}")
        if not callable(handler):
            raise TypeError("handler must be callable")
        self.handlers[action] = handler

    @staticmethod
    def _now() -> str:
        return datetime.now(timezone.utc).isoformat()

    def _record(self, plan: TaskPlan, task: Task, status: str, detail: Any) -> None:
        safe_detail = json.dumps(detail, ensure_ascii=False, default=str, sort_keys=True)
        with self.db:
            self.db.execute(
                """INSERT INTO task_events
                (event_id,plan_id,owner_id,task_id,action,status,detail_json,created_at)
                VALUES(?,?,?,?,?,?,?,?)""",
                (str(uuid.uuid4()), plan.plan_id, plan.owner_id, task.task_id,
                 task.action, status, safe_detail, self._now()),
            )

    def run(
        self,
        plan: TaskPlan,
        *,
        session_token: str,
        execute: bool = False,
        approval_ids: Mapping[str, str] | None = None,
        emergency_stop: bool = False,
    ) -> dict[str, Any]:
        if not isinstance(plan, TaskPlan):
            raise TypeError("TaskPlan required")
        authenticated_owner = self.approvals.authenticator.verify_session(session_token)
        if authenticated_owner is None:
            raise PermissionError("a valid authenticated owner session is required")
        if plan.owner_id != authenticated_owner:
            raise PermissionError("task plan owner does not match authenticated session")
        approval_ids = approval_ids or {}
        graph = {task.task_id: list(task.depends_on) for task in plan.tasks}
        order = RITA.order(graph)
        by_id = {task.task_id: task for task in plan.tasks}
        results: dict[str, Any] = {}
        statuses: dict[str, str] = {}
        for task_id in order:
            task = by_id[task_id]
            successful_states = {"SUCCEEDED"} if execute else {"DRY_RUN_READY"}
            failed_dependencies = [d for d in task.depends_on if statuses.get(d) not in successful_states]
            if failed_dependencies:
                statuses[task_id] = "SKIPPED_DEPENDENCY_FAILED"
                self._record(plan, task, statuses[task_id], {"failed_dependencies": failed_dependencies})
                continue
            if task.action not in self.handlers:
                statuses[task_id] = "BLOCKED_NO_HANDLER"
                self._record(plan, task, statuses[task_id], {"reason": "handler_not_registered"})
                continue
            if not execute:
                statuses[task_id] = "DRY_RUN_READY"
                self._record(plan, task, statuses[task_id], {"payload_keys": sorted(task.payload)})
                continue
            decision = self.approvals.authorize(
                session_token=session_token,
                action=task.action,
                payload=task.payload,
                approval_id=approval_ids.get(task.task_id),
                emergency_stop=emergency_stop,
            )
            if not decision["authorized"]:
                statuses[task_id] = "BLOCKED_APPROVAL"
                self._record(plan, task, statuses[task_id], decision)
                continue
            try:
                output = self.handlers[task.action](dict(task.payload))
                json.dumps(output, ensure_ascii=False, default=str)
                results[task_id] = output
                statuses[task_id] = "SUCCEEDED"
                self._record(plan, task, statuses[task_id], {"output": output})
            except Exception as exc:
                statuses[task_id] = "FAILED"
                self._record(plan, task, statuses[task_id], {
                    "error_type": type(exc).__name__, "error": str(exc)[:500],
                })
        return {
            "plan_id": plan.plan_id,
            "owner_id": authenticated_owner,
            "objective": plan.objective,
            "execution_requested": execute,
            "order": order,
            "statuses": statuses,
            "results": results,
            "completed": all(value == "SUCCEEDED" for value in statuses.values()),
            "system_boundary": "Only explicitly registered handlers run; no model, browser, shell or network adapter is included.",
        }

    def events(self, plan_id: str, *, session_token: str, limit: int = 200) -> list[dict[str, Any]]:
        owner_id = self.approvals.authenticator.verify_session(session_token)
        if owner_id is None:
            raise PermissionError("a valid authenticated owner session is required")
        if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 1000:
            raise ValueError("limit must be between 1 and 1000")
        rows = self.db.execute(
            """SELECT * FROM task_events WHERE plan_id=? AND owner_id=?
            ORDER BY created_at,rowid LIMIT ?""",
            (plan_id, owner_id, limit),
        ).fetchall()
        output = []
        for row in rows:
            item = dict(row)
            item["detail"] = json.loads(item.pop("detail_json"))
            output.append(item)
        return output

    def close(self) -> None:
        self.db.close()

    def __enter__(self) -> "TaskOrchestrator":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()
