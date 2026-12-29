"""Append-only in-memory audit chain for policy decisions.

The chain detects accidental edits within this process. It is not durable,
tamper-proof storage, a signature system, or a substitute for external logging.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from typing import Any


@dataclass(frozen=True)
class AuditEntry:
    sequence: int
    event: dict[str, Any]
    previous_hash: str
    entry_hash: str


class InMemoryAuditChain:
    def __init__(self) -> None:
        self._entries: list[AuditEntry] = []

    @property
    def entries(self) -> tuple[AuditEntry, ...]:
        return tuple(self._entries)

    def append(self, event: dict[str, Any]) -> AuditEntry:
        if not isinstance(event, dict) or not event:
            raise ValueError("a non-empty event dictionary is required")
        safe_event = json.loads(json.dumps(event, sort_keys=True, ensure_ascii=False))
        previous = self._entries[-1].entry_hash if self._entries else "GENESIS"
        sequence = len(self._entries) + 1
        payload = {"sequence": sequence, "event": safe_event, "previous_hash": previous}
        digest = hashlib.sha256(
            json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
            .encode("utf-8")
        ).hexdigest()
        entry = AuditEntry(sequence, safe_event, previous, digest)
        self._entries.append(entry)
        return entry

    def verify(self) -> bool:
        previous = "GENESIS"
        for index, entry in enumerate(self._entries, start=1):
            if entry.sequence != index or entry.previous_hash != previous:
                return False
            payload = {
                "sequence": entry.sequence,
                "event": entry.event,
                "previous_hash": entry.previous_hash,
            }
            expected = hashlib.sha256(
                json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
                .encode("utf-8")
            ).hexdigest()
            if entry.entry_hash != expected:
                return False
            previous = entry.entry_hash
        return True
