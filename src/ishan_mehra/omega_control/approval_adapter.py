"""Approval-ledger adapter with an explicit trusted-authentication boundary.

This adapter authorizes only. It does not authenticate a human by itself and
never executes external actions. Production use requires a host authenticator
backed by a real authentication ceremony.
"""
from __future__ import annotations

import hashlib
import json
from typing import Protocol

from ..control_plane import Approval, ApprovalLedger
from .contracts import Decision, PolicyResult
from .policy_engine import PolicyEngine


class OwnerAuthenticator(Protocol):
    """Trusted authentication boundary supplied by the host application."""
    def authenticate(self, context: object) -> str | None:
        """Return authenticated owner ID, or None when authentication fails."""
        ...


def payload_digest(payload: dict) -> str:
    if not isinstance(payload, dict):
        raise TypeError("payload must be a dictionary")
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"),
                         ensure_ascii=False, allow_nan=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


class ApprovalLedgerAdapter:
    """Connect policy evaluation to one-use approvals and trusted authentication."""
    def __init__(self, ledger: ApprovalLedger, *, owner_id: str,
                 authenticator: OwnerAuthenticator | None = None,
                 policy_engine: PolicyEngine | None = None) -> None:
        if not isinstance(ledger, ApprovalLedger):
            raise TypeError("ledger must be an ApprovalLedger")
        if not isinstance(owner_id, str) or not owner_id.strip():
            raise ValueError("owner_id must be non-empty")
        self.ledger = ledger
        self.owner_id = owner_id.strip()
        self.authenticator = authenticator
        self.policy_engine = policy_engine if policy_engine is not None else PolicyEngine()

    def _authenticated_owner(self, owner_context: object) -> str | None:
        if self.authenticator is None or owner_context is None:
            return None
        try:
            result = self.authenticator.authenticate(owner_context)
            return result if isinstance(result, str) and result.strip() else None
        except Exception:
            return None

    def grant_approval(self, *, owner_context: object, action: str,
                       payload: dict, ttl_seconds: int = 300) -> Approval:
        """Grant only after the trusted host authenticator confirms the Owner."""
        if self._authenticated_owner(owner_context) != self.owner_id:
            raise PermissionError("trusted Owner authentication failed")
        if not isinstance(action, str) or not action.strip():
            raise ValueError("action must be a non-empty string")
        if not isinstance(payload, dict):
            raise TypeError("payload must be a dictionary")
        # Validate canonical JSON before mutating the approval ledger.
        payload_digest(payload)
        return self.ledger.grant(owner_id=self.owner_id, action=action.strip().lower(),
                                 payload=payload, ttl_seconds=ttl_seconds)

    def evaluate(self, action: str, *, payload: dict,
                 approval_token: str | None = None,
                 owner_context: object | None = None,
                 emergency_stop: bool = False) -> PolicyResult:
        """Evaluate scope and policy; consequential approval needs fresh auth."""
        if not isinstance(payload, dict):
            return PolicyResult(action if isinstance(action, str) else "",
                                Decision.DENY, "Payload must be a dictionary.",
                                self.policy_engine.POLICY_VERSION)
        normalized = action.strip().lower() if isinstance(action, str) else ""
        if not normalized:
            return PolicyResult("", Decision.DENY, "Action must be a non-empty string.",
                                self.policy_engine.POLICY_VERSION)
        try:
            digest = payload_digest(payload)
        except (TypeError, ValueError, OverflowError):
            return PolicyResult(normalized, Decision.DENY,
                                "Payload is not valid canonical JSON.", self.policy_engine.POLICY_VERSION)
        if type(emergency_stop) is not bool:
            return PolicyResult(normalized, Decision.DENY,
                                "Emergency-stop flag must be a boolean.",
                                self.policy_engine.POLICY_VERSION)
        if emergency_stop:
            return PolicyResult(normalized, Decision.DENY,
                                "Emergency stop is active; all actions are blocked.",
                                self.policy_engine.POLICY_VERSION)
        authenticated_owner = self._authenticated_owner(owner_context)

        def verify(token: str, requested_action: str, requested_digest: str) -> bool:
            if authenticated_owner != self.owner_id:
                return False
            if requested_action != normalized or requested_digest != digest:
                return False
            try:
                decision = self.ledger.authorize(owner_id=authenticated_owner,
                    action=normalized, payload=payload, approval_id=token)
                return decision.get("authorized") is True
            except Exception:
                return False

        return self.policy_engine.evaluate(normalized, payload_digest=digest,
            approval_token=approval_token, payload=payload, approval_verifier=verify)
