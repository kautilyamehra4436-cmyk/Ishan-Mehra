"""Owner-controlled approval ledger and append-only action audit.

This module authorizes requests only. It deliberately does not execute actions,
payments, network requests, shell commands, or messages.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import hashlib
import json
import sqlite3
import uuid
from pathlib import Path
from typing import Any


FINANCIAL_ACTIONS = {
    "payment", "purchase", "transfer", "investment", "refund",
    "subscription", "fee_payment", "withdrawal",
}
CONSEQUENTIAL_ACTIONS = FINANCIAL_ACTIONS | {
    "send_email", "send_message", "publish_post", "create_contract",
    "change_account_settings", "delete_remote_data",
    # OMEGA TRI-CORE actions requiring explicit, scoped Owner approval.
    "create_draft_pull_request", "write_existing_branch", "merge_pull_request",
    "deploy", "change_policy", "change_identity_or_credentials",
    "financial_action", "delete_or_overwrite",
}
LOW_RISK_ACTIONS = {"local_calculation", "local_markdown_report", "read_only_research"}


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _iso(value: datetime) -> str:
    if value.tzinfo is None:
        raise ValueError("datetime must be timezone-aware")
    return value.astimezone(timezone.utc).isoformat()


def _payload_digest(payload: dict[str, Any]) -> str:
    if not isinstance(payload, dict):
        raise TypeError("payload must be a dict")
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"),
                         ensure_ascii=False, allow_nan=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


@dataclass(frozen=True)
class Approval:
    approval_id: str
    owner_id: str
    action: str
    payload_digest: str
    expires_at: str


class ApprovalLedger:
    """SQLite-backed, one-use, exact-action approval ledger.

    The caller must authenticate the owner before calling grant().
    This class is not an authentication provider and does not execute actions.
    """

    def __init__(self, database: str | Path = ":memory:"):
        self.db = sqlite3.connect(str(database))
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys = ON")
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS approvals (
                approval_id TEXT PRIMARY KEY,
                owner_id TEXT NOT NULL,
                action TEXT NOT NULL,
                payload_digest TEXT NOT NULL,
                created_at TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                used_at TEXT,
                revoked_at TEXT
            );
            CREATE TABLE IF NOT EXISTS action_audit (
                event_id TEXT PRIMARY KEY,
                owner_id TEXT NOT NULL,
                action TEXT NOT NULL,
                payload_digest TEXT NOT NULL,
                authorized INTEGER NOT NULL,
                reason TEXT NOT NULL,
                approval_id TEXT,
                created_at TEXT NOT NULL
            );
        """)
        self.db.commit()

    def grant(
        self, *, owner_id: str, action: str, payload: dict[str, Any],
        ttl_seconds: int = 300, now: datetime | None = None,
    ) -> Approval:
        """Record explicit owner approval for one exact action and payload.

        Authentication and confirmation UI must happen before this method.
        """
        if not isinstance(owner_id, str) or not owner_id.strip():
            raise ValueError("owner_id required")
        if not isinstance(action, str) or not action.strip():
            raise ValueError("action required")
        if not isinstance(payload, dict):
            raise TypeError("payload must be a dict")
        if not isinstance(ttl_seconds, int) or isinstance(ttl_seconds, bool) or not 1 <= ttl_seconds <= 3600:
            raise ValueError("ttl_seconds must be between 1 and 3600")
        current = _utcnow() if now is None else now
        if not isinstance(current, datetime) or current.tzinfo is None or current.utcoffset() is None:
            raise ValueError("now must be a timezone-aware datetime")
        _payload_digest(payload)  # Validate canonical JSON before inserting an approval.
        approval = Approval(
            approval_id=str(uuid.uuid4()),
            owner_id=owner_id.strip(),
            action=action.strip(),
            payload_digest=_payload_digest(payload),
            expires_at=_iso(current + timedelta(seconds=ttl_seconds)),
        )
        self.db.execute(
            """INSERT INTO approvals
            (approval_id, owner_id, action, payload_digest, created_at, expires_at)
            VALUES (?, ?, ?, ?, ?, ?)""",
            (approval.approval_id, approval.owner_id, approval.action,
             approval.payload_digest, _iso(current), approval.expires_at),
        )
        self.db.commit()
        return approval

    def revoke(self, approval_id: str, *, now: datetime | None = None) -> bool:
        if not isinstance(approval_id, str) or not approval_id.strip():
            return False
        current = _utcnow() if now is None else now
        if not isinstance(current, datetime) or current.tzinfo is None or current.utcoffset() is None:
            raise ValueError("now must be a timezone-aware datetime")
        cur = self.db.execute(
            "UPDATE approvals SET revoked_at=? WHERE approval_id=? AND used_at IS NULL AND revoked_at IS NULL",
            (_iso(current), approval_id),
        )
        self.db.commit()
        return cur.rowcount == 1

    def authorize(
        self, *, owner_id: str, action: str, payload: dict[str, Any],
        approval_id: str | None = None, emergency_stop: bool = False,
        now: datetime | None = None,
    ) -> dict[str, Any]:
        """Authorize and audit a request; never performs the requested action."""
        if not isinstance(owner_id, str) or not owner_id.strip():
            raise ValueError("owner_id required")
        if not isinstance(action, str) or not action.strip():
            raise ValueError("action required")
        if type(emergency_stop) is not bool:
            raise ValueError("emergency_stop must be a boolean")
        if approval_id is not None and (not isinstance(approval_id, str) or not approval_id.strip()):
            raise ValueError("approval_id must be a non-empty string when provided")
        current = _utcnow() if now is None else now
        if not isinstance(current, datetime) or current.tzinfo is None or current.utcoffset() is None:
            raise ValueError("now must be a timezone-aware datetime")
        digest = _payload_digest(payload)
        reason = "denied_by_default"
        authorized = False

        if emergency_stop:
            reason = "emergency_stop_active"
        elif action in LOW_RISK_ACTIONS:
            authorized, reason = True, "allowlisted_low_risk"
        elif action not in CONSEQUENTIAL_ACTIONS:
            reason = "action_not_allowlisted"
        elif not approval_id:
            reason = "explicit_owner_approval_required"
        else:
            row = self.db.execute(
                "SELECT * FROM approvals WHERE approval_id=?",
                (approval_id,),
            ).fetchone()
            if row is None:
                reason = "approval_not_found"
            elif row["owner_id"] != owner_id:
                reason = "approval_owner_mismatch"
            elif row["action"] != action or row["payload_digest"] != digest:
                reason = "approval_scope_mismatch"
            elif row["revoked_at"] is not None:
                reason = "approval_revoked"
            elif row["used_at"] is not None:
                reason = "approval_already_used"
            elif current >= datetime.fromisoformat(row["expires_at"]):
                reason = "approval_expired"
            else:
                cur = self.db.execute(
                    "UPDATE approvals SET used_at=? WHERE approval_id=? AND used_at IS NULL AND revoked_at IS NULL",
                    (_iso(current), approval_id),
                )
                if cur.rowcount == 1:
                    authorized, reason = True, "approved_once_for_exact_action"
                else:
                    reason = "approval_already_consumed"

        self.db.execute(
            """INSERT INTO action_audit
            (event_id, owner_id, action, payload_digest, authorized, reason, approval_id, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (str(uuid.uuid4()), owner_id, action, digest, int(authorized),
             reason, approval_id, _iso(current)),
        )
        self.db.commit()
        return {
            "authorized": authorized,
            "executed": False,
            "reason": reason,
            "action": action,
            "approval_id": approval_id,
        }

    def audit_events(self, limit: int = 100) -> list[dict[str, Any]]:
        if type(limit) is not int or not 1 <= limit <= 1000:
            raise ValueError("limit must be between 1 and 1000")
        rows = self.db.execute(
            "SELECT * FROM action_audit ORDER BY created_at DESC, rowid DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [dict(row) for row in rows]

    def close(self) -> None:
        self.db.close()
