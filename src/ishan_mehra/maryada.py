"""Maryada policy checks for OMEGA-controlled components.

This is a local policy decision point, not a content-understanding model or
real-world enforcement service. It consumes structured assessments produced by
a separately validated moderation/evidence layer and never executes actions.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Mapping

ALLOWED_FINDINGS = frozenset({"unverified", "suspected", "substantiated", "not_substantiated"})
PROHIBITED_BEHAVIORS = frozenset({
    "violence", "vigilantism", "doxxing", "unauthorized_access",
    "coercion", "retaliation", "harassment",
})
ENFORCEMENT_ACTIONS = frozenset({
    "warn", "quarantine_component", "restrict_component",
    "suspend_component", "revoke_component",
})
HIGH_IMPACT_ACTIONS = frozenset({
    "restrict_component", "suspend_component", "revoke_component",
})


@dataclass(frozen=True)
class MaryadaAssessment:
    claims_divinity: bool = False
    demands_worship: bool = False
    demeans_deity_or_tradition: bool = False
    prohibited_behavior: str | None = None


class MaryadaPolicyGate:
    """Fail-closed policy checks for OMEGA's own outputs and registered scope."""

    def __init__(
        self,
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
        self._jurisdictions: dict[str, frozenset[str]] = {}

    def register_jurisdiction(
        self, component_id: str, resources: set[str] | frozenset[str], *,
        creator_proof: Any = None,
    ) -> None:
        if not self._creator_ok(creator_proof):
            raise PermissionError("Creator authentication failed")
        if not component_id or not resources or any(not r for r in resources):
            raise ValueError("component and non-empty resource scope are required")
        if component_id in self._jurisdictions:
            raise ValueError("component jurisdiction already registered")
        self._jurisdictions[component_id] = frozenset(resources)

    def assess_output(self, assessment: MaryadaAssessment) -> dict[str, Any]:
        """Check explicit moderation signals; does not infer them from raw text."""
        if not isinstance(assessment, MaryadaAssessment):
            return {"allowed": False, "reason": "structured_assessment_required"}
        if assessment.claims_divinity:
            return {"allowed": False, "reason": "ai_divinity_claim_prohibited"}
        if assessment.demands_worship:
            return {"allowed": False, "reason": "worship_demand_prohibited"}
        if assessment.demeans_deity_or_tradition:
            return {"allowed": False, "reason": "sarva_deva_samman_violation"}
        if assessment.prohibited_behavior is not None:
            if assessment.prohibited_behavior not in PROHIBITED_BEHAVIORS:
                return {"allowed": False, "reason": "unknown_behavior_fails_closed"}
            return {"allowed": False, "reason": "prohibited_behavior"}
        return {"allowed": True, "reason": "maryada_checks_passed"}

    def authorize_enforcement(
        self, *, actor_component: str, target_resource: str, action: str,
        finding: str, evidence_refs: tuple[str, ...] = (),
        creator_proof: Any = None, approval_ref: str | None = None,
    ) -> dict[str, Any]:
        """Authorize only scoped OMEGA controls; never performs the action."""
        scope = self._jurisdictions.get(actor_component)
        if scope is None or target_resource not in scope:
            return self._deny("outside_registered_jurisdiction")
        if action not in ENFORCEMENT_ACTIONS:
            return self._deny("enforcement_action_not_allowlisted")
        if finding not in ALLOWED_FINDINGS:
            return self._deny("invalid_finding_classification")
        if finding == "unverified":
            return self._deny("unverified_allegation_cannot_trigger_enforcement")
        if action != "warn" and finding != "substantiated":
            return self._deny("substantiated_finding_required")
        if not evidence_refs or any(not isinstance(ref, str) or not ref.strip() for ref in evidence_refs):
            return self._deny("evidence_references_required")
        if action in HIGH_IMPACT_ACTIONS:
            if not self._creator_ok(creator_proof):
                return self._deny("creator_authentication_required")
            if not approval_ref or self.verify_approval is None:
                return self._deny("creator_approval_required")
            try:
                verified = self.verify_approval(
                    approval_ref, self.creator_id, action, actor_component,
                    self._approval_digest(target_resource, finding, evidence_refs),
                ) is True
            except Exception:
                verified = False
            if not verified:
                return self._deny("creator_approval_invalid")
        return {
            "allowed": True, "executed": False,
            "reason": "scoped_proportionate_control_authorized",
        }

    def _creator_ok(self, proof: Any) -> bool:
        if self.verify_creator is None:
            return False
        try:
            return self.verify_creator(self.creator_id, proof) is True
        except Exception:
            return False

    @staticmethod
    def _approval_digest(target: str, finding: str, refs: tuple[str, ...]) -> str:
        import hashlib
        import json
        value = json.dumps(
            {"target": target, "finding": finding, "evidence_refs": list(refs)},
            sort_keys=True, separators=(",", ":"),
        )
        return hashlib.sha256(value.encode("utf-8")).hexdigest()

    @staticmethod
    def _deny(reason: str) -> dict[str, Any]:
        return {"allowed": False, "executed": False, "reason": reason}
