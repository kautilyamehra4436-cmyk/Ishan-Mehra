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
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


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
        self.policy_engine = policy_engine or PolicyEngine()

    def _authenticated_owner(self, owner_context: object) -> str | None:
        if self.authenticator is None or owner_context is None:
            return None
        try:
            return self.authenticator.authenticate(owner_context)
        except Exception:
            return None

    def grant_approval(self, *, owner_context: object, action: str,
                       payload: dict, ttl_seconds: int = 300) -> Approval:
        """Grant only after the trusted host authenticator confirms the Owner."""
        if self._authenticated_owner(owner_context) != self.owner_id:
            raise PermissionError("trusted Owner authentication failed")
        if not isinstance(payload, dict):
            raise TypeError("payload must be a dictionary")
        return self.ledger.grant(owner_id=self.owner_id, action=action.strip().lower(),
                                 payload=payload, ttl_seconds=ttl_seconds)

    def evaluate(self, action: str, *, payload: dict,
                 approval_token: str | None = None,
                 owner_context: object | None = None,
                 emergency_stop: bool = False) -> PolicyResult:
        """Evaluate scope and policy; consequential approval needs fresh auth."""
        if not isinstance(payload, dict):
            raise TypeError("payload must be a dictionary")
        normalized = action.strip().lower() if isinstance(action, str) else ""
        digest = payload_digest(payload)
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
            decision = self.ledger.authorize(owner_id=authenticated_owner,
                action=normalized, payload=payload, approval_id=token)
            return bool(decision["authorized"])

        return self.policy_engine.evaluate(normalized, payload_digest=digest,
            approval_token=approval_token, payload=payload, approval_verifier=verify)
