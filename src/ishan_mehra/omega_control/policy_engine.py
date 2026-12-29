"""Fail-closed policy evaluator; authentication is supplied by a future boundary."""

from __future__ import annotations

from .contracts import Action, Decision, PolicyResult


class PolicyEngine:
    """Evaluate actions against a fixed allowlist and approval-required set.

    This prototype does not authenticate an Owner and does not execute actions.
    Callers must enforce the returned decision before invoking any external tool.
    """

    POLICY_VERSION = "1.0"

    _AUTO_ALLOWED = frozenset(
        {
            Action.READ_REPOSITORY.value,
            Action.READ_PULL_REQUEST.value,
            Action.READ_CI_STATUS.value,
            Action.RESEARCH.value,
            Action.PROPOSE_CODE.value,
            Action.CREATE_ISOLATED_BRANCH.value,
            Action.RUN_TESTS.value,
        }
    )

    _APPROVAL_REQUIRED = frozenset(
        {
            Action.CREATE_DRAFT_PULL_REQUEST.value,
            Action.WRITE_EXISTING_BRANCH.value,
            Action.MERGE_PULL_REQUEST.value,
            Action.DEPLOY.value,
            Action.CHANGE_POLICY.value,
            Action.CHANGE_IDENTITY_OR_CREDENTIALS.value,
            Action.FINANCIAL_ACTION.value,
            Action.DELETE_OR_OVERWRITE.value,
        }
    )

    def evaluate(self, action: str, *, owner_approved: bool = False) -> PolicyResult:
        """Return a deterministic decision; unknown actions are denied."""
        normalized = action.strip().lower() if isinstance(action, str) else ""

        if normalized in self._AUTO_ALLOWED:
            return PolicyResult(
                action=normalized,
                decision=Decision.ALLOW,
                reason="Action is in the v1.0 low-risk allowlist.",
                policy_version=self.POLICY_VERSION,
            )

        if normalized in self._APPROVAL_REQUIRED:
            if owner_approved:
                return PolicyResult(
                    action=normalized,
                    decision=Decision.ALLOW,
                    reason="Owner approval asserted by caller; production must verify exact-payload approval.",
                    policy_version=self.POLICY_VERSION,
                )
            return PolicyResult(
                action=normalized,
                decision=Decision.APPROVAL_REQUIRED,
                reason="Explicit Owner approval is required for this consequential action.",
                policy_version=self.POLICY_VERSION,
            )

        return PolicyResult(
            action=normalized,
            decision=Decision.DENY,
            reason="Unknown action; policy is fail-closed.",
            policy_version=self.POLICY_VERSION,
        )
