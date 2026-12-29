"""Fail-closed policy evaluator with an injected approval-verification seam."""

from __future__ import annotations

from collections.abc import Callable

from .contracts import Action, Decision, PolicyResult


ApprovalVerifier = Callable[[str, str, str], bool]


class PolicyEngine:
    """Evaluate actions against a fixed allowlist and approval-required set.

    The optional verifier receives (approval_token, action, payload_digest).
    No verifier is trusted by default. A production verifier must authenticate
    the Owner and enforce expiry, revocation, one-use semantics, and exact-payload
    binding. This module does not execute external actions.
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

    def __init__(self, approval_verifier: ApprovalVerifier | None = None) -> None:
        self._approval_verifier = approval_verifier

    def evaluate(
        self,
        action: str,
        *,
        payload_digest: str = "",
        approval_token: str | None = None,
    ) -> PolicyResult:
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
            verified = False
            if (
                self._approval_verifier is not None
                and approval_token
                and payload_digest
            ):
                verified = bool(
                    self._approval_verifier(
                        approval_token, normalized, payload_digest
                    )
                )
            if verified:
                return PolicyResult(
                    action=normalized,
                    decision=Decision.ALLOW,
                    reason="Injected verifier accepted the exact action and payload approval.",
                    policy_version=self.POLICY_VERSION,
                )
            return PolicyResult(
                action=normalized,
                decision=Decision.APPROVAL_REQUIRED,
                reason="A valid Owner approval bound to this exact action and payload is required.",
                policy_version=self.POLICY_VERSION,
            )

        return PolicyResult(
            action=normalized,
            decision=Decision.DENY,
            reason="Unknown action; policy is fail-closed.",
            policy_version=self.POLICY_VERSION,
        )
