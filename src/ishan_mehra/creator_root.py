"""Fail-closed Creator Root policy gate (prototype; no action execution).

This module makes authorization decisions only. It does not authenticate a
human by itself, store credentials, or execute the requested operation.
Production wiring must inject independently verified identity and approval
callbacks and protect the SQLite database at the operating-system level.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import sqlite3
import uuid
from pathlib import Path
from typing import Any, Callable

LOW_RISK_ACTIONS = frozenset({
    "read_only_research",
    "local_calculation",
    "local_markdown_report",
})
PRIVILEGED_ACTIONS = frozenset({
    "payment", "purchase", "transfer", "investment", "refund",
    "send_email", "send_message", "publish_post", "delete_data",
    "change_account_settings", "deploy", "merge", "activate_component",
})


def _utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _digest(value: Any) -> str:
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class Component:
    component_id: str
    capabilities: frozenset[str]
    enabled: bool = True


class CreatorRootGate:
    """Central policy decision point; defaults to DENY.

    verify_creator(owner_id, proof) and verify_approval(...) must be supplied
    by a trusted authentication/approval service. Missing callbacks fail closed.
    """

    def __init__(
        self,
        database: str | Path = ":memory:",
        *,
        creator_id: str,
        verify_creator: Callable[[str, Any], bool] | None = None,
        verify_approval: Callable[[str, str, str, str, str], bool] | None = None,
    ) -> None:
        if not creator_id or not creator_id.strip():
            raise ValueError("creator_id is required")
        self.creator_id = creator_id.strip()
        self.verify_creator = verify_creator
        self.verify_approval = verify_approval
        self.components: dict[str, Component] = {}
        self.paused = True
        self.db = sqlite3.connect(str(database))
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.execute("""
            CREATE TABLE IF NOT EXISTS creator_audit (
                sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                event_id TEXT UNIQUE NOT NULL,
                created_at TEXT NOT NULL,
                component_id TEXT NOT NULL,
                principal_id TEXT NOT NULL,
                action TEXT NOT NULL,
                payload_digest TEXT NOT NULL,
                allowed INTEGER NOT NULL,
                reason TEXT NOT NULL,
                previous_hash TEXT NOT NULL,
                event_hash TEXT NOT NULL
            )
        """)
        self.db.commit()

    def register_component(self, component: Component, *, creator_proof: Any = None) -> None:
        """Register a component only after independent Creator authentication."""
        if not self._creator_authenticated(self.creator_id, creator_proof):
            raise PermissionError("Creator authentication failed; registration denied")
        if not component.component_id or not component.capabilities:
            raise ValueError("component id and at least one capability are required")
        if component.component_id in self.components:
            raise ValueError("component already registered")
        self.components[component.component_id] = component

    def set_paused(self, paused: bool, *, creator_proof: Any = None) -> None:
        if not self._creator_authenticated(self.creator_id, creator_proof):
            raise PermissionError("Creator authentication failed; state change denied")
        if not isinstance(paused, bool):
            raise TypeError("paused must be bool")
        self.paused = paused

    def _creator_authenticated(self, principal_id: str, proof: Any) -> bool:
        if principal_id != self.creator_id or self.verify_creator is None:
            return False
        try:
            return self.verify_creator(principal_id, proof) is True
        except Exception:
            return False

    def authorize(
        self,
        *,
        component_id: str,
        principal_id: str,
        action: str,
        payload: dict[str, Any],
        creator_proof: Any = None,
        approval_ref: str | None = None,
    ) -> dict[str, Any]:
        """Return a decision and append an audit event. Never execute action."""
        if not isinstance(payload, dict):
            raise TypeError("payload must be a dict")
        component = self.components.get(component_id)
        allowed = False
        reason = "deny_by_default"

        if self.paused:
            reason = "root_kernel_paused"
        elif component is None or not component.enabled:
            reason = "component_unregistered_or_disabled"
        elif action not in component.capabilities:
            reason = "capability_not_granted"
        elif principal_id != self.creator_id and action in PRIVILEGED_ACTIONS:
            reason = "creator_only_action"
        elif action in LOW_RISK_ACTIONS:
            allowed, reason = True, "registered_low_risk_capability"
        elif action in PRIVILEGED_ACTIONS:
            if not self._creator_authenticated(principal_id, creator_proof):
                reason = "creator_authentication_failed"
            elif not approval_ref or self.verify_approval is None:
                reason = "independent_approval_verification_required"
            else:
                try:
                    valid = self.verify_approval(
                        approval_ref, principal_id, action, component_id, _digest(payload)
                    ) is True
                except Exception:
                    valid = False
                if valid:
                    allowed, reason = True, "creator_authenticated_and_approval_verified"
                else:
                    reason = "approval_invalid_or_unverifiable"
        else:
            reason = "action_not_allowlisted"

        event = self._append_audit(
            component_id=component_id,
            principal_id=principal_id,
            action=action,
            payload_digest=_digest(payload),
            allowed=allowed,
            reason=reason,
        )
        return {
            "allowed": allowed,
            "executed": False,
            "reason": reason,
            "event_id": event["event_id"],
            "event_hash": event["event_hash"],
        }

    def _append_audit(
        self, *, component_id: str, principal_id: str, action: str,
        payload_digest: str, allowed: bool, reason: str,
    ) -> dict[str, Any]:
        previous = self.db.execute(
            "SELECT event_hash FROM creator_audit ORDER BY sequence DESC LIMIT 1"
        ).fetchone()
        previous_hash = previous[0] if previous else "GENESIS"
        event = {
            "event_id": str(uuid.uuid4()),
            "created_at": _utc(),
            "component_id": component_id,
            "principal_id": principal_id,
            "action": action,
            "payload_digest": payload_digest,
            "allowed": allowed,
            "reason": reason,
            "previous_hash": previous_hash,
        }
        event_hash = _digest(event)
        with self.db:
            self.db.execute("""
                INSERT INTO creator_audit
                (event_id, created_at, component_id, principal_id, action,
                 payload_digest, allowed, reason, previous_hash, event_hash)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                event["event_id"], event["created_at"], component_id, principal_id,
                action, payload_digest, int(allowed), reason, previous_hash, event_hash,
            ))
        event["event_hash"] = event_hash
        return event

    def verify_audit_chain(self) -> bool:
        rows = self.db.execute("""
            SELECT event_id, created_at, component_id, principal_id, action,
                   payload_digest, allowed, reason, previous_hash, event_hash
            FROM creator_audit ORDER BY sequence
        """).fetchall()
        previous_hash = "GENESIS"
        for row in rows:
            event = {
                "event_id": row[0], "created_at": row[1], "component_id": row[2],
                "principal_id": row[3], "action": row[4], "payload_digest": row[5],
                "allowed": bool(row[6]), "reason": row[7], "previous_hash": row[8],
            }
            if row[8] != previous_hash or _digest(event) != row[9]:
                return False
            previous_hash = row[9]
        return True

    def audit_events(self) -> list[dict[str, Any]]:
        self.db.row_factory = sqlite3.Row
        return [dict(row) for row in self.db.execute(
            "SELECT * FROM creator_audit ORDER BY sequence"
        ).fetchall()]

    def close(self) -> None:
        self.db.close()
