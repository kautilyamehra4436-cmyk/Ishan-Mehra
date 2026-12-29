"""In-memory append-only hash-linked audit prototype."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from hashlib import sha256
import json
from typing import Any

GENESIS_HASH = "0" * 64


@dataclass(frozen=True)
class AuditEvent:
    sequence: int
    task_id: str
    actor: str
    action: str
    decision: str
    reason: str
    previous_hash: str
    event_hash: str


class AuditRecorder:
    """Append events and verify hash links.

    Process-local only: not durable, externally anchored, or tamper-proof.
    """
    def __init__(self) -> None:
        self._events: list[AuditEvent] = []

    @staticmethod
    def _digest(payload: dict[str, Any]) -> str:
        encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"),
                             ensure_ascii=False, allow_nan=False).encode("utf-8")
        return sha256(encoded).hexdigest()

    def append(self, *, task_id: str, actor: str, action: str,
               decision: str, reason: str) -> AuditEvent:
        fields = (("task_id", task_id), ("actor", actor), ("action", action),
                  ("decision", decision), ("reason", reason))
        for name, value in fields:
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")
        previous_hash = self._events[-1].event_hash if self._events else GENESIS_HASH
        sequence = len(self._events) + 1
        payload = {"sequence": sequence, "task_id": task_id, "actor": actor,
                   "action": action, "decision": decision, "reason": reason,
                   "previous_hash": previous_hash}
        event = AuditEvent(**payload, event_hash=self._digest(payload))
        self._events.append(event)
        return event

    def events(self) -> tuple[AuditEvent, ...]:
        return tuple(self._events)

    def verify(self) -> bool:
        previous_hash = GENESIS_HASH
        try:
            for expected_sequence, event in enumerate(self._events, start=1):
                if (not isinstance(event, AuditEvent)
                        or type(event.sequence) is not int
                        or event.sequence != expected_sequence):
                    return False
                string_fields = (event.task_id, event.actor, event.action, event.decision,
                                 event.reason, event.previous_hash, event.event_hash)
                if any(not isinstance(value, str) or not value for value in string_fields):
                    return False
                if event.previous_hash != previous_hash:
                    return False
                if (len(event.previous_hash) != 64
                        or any(ch not in "0123456789abcdef" for ch in event.previous_hash)):
                    return False
                payload = asdict(event)
                supplied_hash = payload.pop("event_hash")
                if (len(supplied_hash) != 64
                        or any(ch not in "0123456789abcdef" for ch in supplied_hash)
                        or supplied_hash != self._digest(payload)):
                    return False
                previous_hash = supplied_hash
        except (AttributeError, TypeError, ValueError, OverflowError):
            return False
        return True
