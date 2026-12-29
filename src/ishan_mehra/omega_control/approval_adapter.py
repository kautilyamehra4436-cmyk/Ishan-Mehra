"""Bridge the OMEGA policy engine to the existing Owner Approval Ledger.

The adapter verifies and consumes a one-use approval for the exact action and
payload. It authorizes only; it never executes an external action.
"""
from __future__ import annotations

import hashlib
import json

from ..control_plane import ApprovalLedger
from .contracts import Decision, PolicyResult
from .policy_engine import PolicyEngine


def payload_digest(payload: dict) -> str:
    """Use the same canonical JSON digest format as ApprovalLedger."""
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


class ApprovalLedgerAdapter:
    """Connect PolicyEngine approval checks to a scoped ApprovalLedger."""

    def __init__(
        self,
        ledger: ApprovalLedger,
        *,
        owner_id: str,
        policy_engine: PolicyEngine | None = None,
    ) -> None:
        if not isinstance(ledger, ApprovalLedger):
            raise TypeError("ledger must be an ApprovalLedger")
        if not isinstance(owner_id, str) or not owner_id.strip():
            raise ValueError("owner_id must be non-empty")
        self.ledger = ledger
        self.owner_id = owner_id.strip()
        self.policy_engine = policy_engine or PolicyEngine()

    def evaluate(
        self,
        action: str,
        *,
        payload: dict,
        approval_token: str | None = None,
        emergency_stop: bool = False,
    ) -> PolicyResult:
        """Evaluate policy and, when required, verify one exact Owner approval."""
        if not isinstance(payload, dict):
            raise TypeError("payload must be a dictionary")
        normalized = action.strip().lower() if isinstance(action, str) else ""
        digest = payload_digest(payload)

        if emergency_stop:
            return PolicyResult(
                action=normalized,
                decision=Decision.DENY,
                reason="Emergency stop is active; all actions are blocked.",
                policy_version=self.policy_engine.POLICY_VERSION,
            )

        def verify(token: str, requested_action: str, requested_digest: str) -> bool:
            if requested_action != normalized or requested_digest != digest:
                return False
            decision = self.ledger.authorize(
                owner_id=self.owner_id,
                action=normalized,
                payload=payload,
                approval_id=token,
                emergency_stop=emergency_stop,
            )
            return bool(decision["authorized"])

        # Use a verifier-bound engine for this evaluation only. This avoids
        # mutating a shared PolicyEngine or retaining approval state in it.
        engine = PolicyEngine(approval_verifier=verify)
        return engine.evaluate(
            normalized,
            payload_digest=digest,
            approval_token=approval_token,
        )
