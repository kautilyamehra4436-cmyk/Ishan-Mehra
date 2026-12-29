"""Safe, platform-neutral state model for OMEGA Phantom Reality Engine.

This is a policy/state prototype, not an Android background service, overlay,
voice listener, authentication provider, or visual renderer.
"""
from dataclasses import dataclass, field
from enum import Enum
from typing import FrozenSet


class Mode(str, Enum):
    NORMAL = "normal"
    GHOST = "ghost"
    PHANTOM = "phantom"
    MAGIC = "magic"
    SHADOW_WORKSPACE = "shadow_workspace"
    EMERGENCY_STOP = "emergency_stop"


class TaskState(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass(frozen=True)
class Task:
    task_id: str
    state: TaskState
    requires_owner_approval: bool = False
    approved_by_owner: bool = False


@dataclass
class PhantomEngine:
    """Controls logical visibility and explicitly permitted task progression."""
    mode: Mode = Mode.NORMAL
    owner_authenticated: bool = False
    permissions: FrozenSet[str] = field(default_factory=frozenset)
    tasks: dict[str, Task] = field(default_factory=dict)
    activity_log: list[str] = field(default_factory=list)

    def _record(self, event: str) -> None:
        self.activity_log.append(event)

    def authenticate_owner(self, authenticated: bool) -> None:
        self.owner_authenticated = bool(authenticated)
        self._record("owner_authenticated" if authenticated else "owner_auth_cleared")

    def set_permissions(self, permissions: set[str]) -> None:
        self.permissions = frozenset(permissions)
        self._record("permissions_updated")

    def enter_ghost(self) -> bool:
        if not self.owner_authenticated:
            self._record("ghost_entry_blocked_auth")
            return False
        self.mode = Mode.GHOST
        self._record("ghost_entered")
        return True

    def summon(self) -> bool:
        if not self.owner_authenticated:
            self._record("summon_blocked_auth")
            return False
        self.mode = Mode.PHANTOM
        self._record("phantom_summoned")
        return True

    def activate_magic_visuals(self) -> bool:
        if not self.owner_authenticated or "visual_effects" not in self.permissions:
            self._record("magic_visuals_blocked")
            return False
        self.mode = Mode.MAGIC
        self._record("magic_visuals_activated")
        return True

    def return_to_normal(self) -> None:
        self.mode = Mode.NORMAL
        self._record("returned_to_normal")

    def emergency_stop(self) -> None:
        self.mode = Mode.EMERGENCY_STOP
        self._record("emergency_stop")
    
    def add_task(self, task: Task) -> None:
        if not task.task_id.strip():
            raise ValueError("task_id must not be blank")
        self.tasks[task.task_id] = task
        self._record("task_added:" + task.task_id)

    def start_task(self, task_id: str) -> bool:
        task = self.tasks.get(task_id)
        if task is None:
            self._record("task_start_blocked_missing:" + task_id)
            return False
        if self.mode == Mode.EMERGENCY_STOP:
            self._record("task_start_blocked_emergency:" + task_id)
            return False
        if task.requires_owner_approval and not task.approved_by_owner:
            self._record("task_start_blocked_approval:" + task_id)
            return False
        if "background_tasks" not in self.permissions:
            self._record("task_start_blocked_permission:" + task_id)
            return False
        self.tasks[task_id] = Task(task_id, TaskState.RUNNING,
                                   task.requires_owner_approval, task.approved_by_owner)
        self._record("task_started:" + task_id)
        return True

    def status(self) -> dict:
        return {
            "mode": self.mode.value,
            "owner_authenticated": self.owner_authenticated,
            "permissions": sorted(self.permissions),
            "tasks": {key: value.state.value for key, value in self.tasks.items()},
            "activity_events": len(self.activity_log),
        }
