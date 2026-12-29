"""Fail-closed policy evaluator with resource-scoped allowlists."""

from __future__ import annotations
from collections.abc import Callable, Mapping
from .contracts import Action, Decision, PolicyResult

ApprovalVerifier = Callable[[str, str, str], bool]

class PolicyEngine:
    """Evaluate actions against configured repositories and branch scope."""
    POLICY_VERSION = "1.1"
    _AUTO_ALLOWED = frozenset({
        Action.READ_REPOSITORY.value, Action.READ_PULL_REQUEST.value,
        Action.READ_CI_STATUS.value, Action.RESEARCH.value,
        Action.PROPOSE_CODE.value, Action.CREATE_ISOLATED_BRANCH.value,
        Action.RUN_TESTS.value,
    })
    _APPROVAL_REQUIRED = frozenset({
        Action.CREATE_DRAFT_PULL_REQUEST.value, Action.WRITE_EXISTING_BRANCH.value,
        Action.MERGE_PULL_REQUEST.value, Action.DEPLOY.value,
        Action.CHANGE_POLICY.value, Action.CHANGE_IDENTITY_OR_CREDENTIALS.value,
        Action.FINANCIAL_ACTION.value, Action.DELETE_OR_OVERWRITE.value,
    })
    _REPOSITORY_SCOPED = frozenset({
        Action.READ_REPOSITORY.value, Action.READ_PULL_REQUEST.value,
        Action.READ_CI_STATUS.value, Action.CREATE_ISOLATED_BRANCH.value,
        Action.CREATE_DRAFT_PULL_REQUEST.value, Action.WRITE_EXISTING_BRANCH.value,
        Action.MERGE_PULL_REQUEST.value,
    })
    _BRANCH_REQUIRED = frozenset({
        Action.CREATE_ISOLATED_BRANCH.value, Action.CREATE_DRAFT_PULL_REQUEST.value,
        Action.WRITE_EXISTING_BRANCH.value, Action.MERGE_PULL_REQUEST.value,
    })

    def __init__(self, approval_verifier: ApprovalVerifier | None = None, *,
                 allowed_repositories: frozenset[str] | set[str] = frozenset(),
                 branch_namespace_prefix: str = "omega/") -> None:
        self._approval_verifier = approval_verifier
        self.allowed_repositories = frozenset(
            x.strip() for x in allowed_repositories if isinstance(x, str) and x.strip()
        )
        if not branch_namespace_prefix or not branch_namespace_prefix.endswith("/"):
            raise ValueError("branch_namespace_prefix must end in '/'")
        self.branch_namespace_prefix = branch_namespace_prefix

    def _scope_error(self, action: str, payload: Mapping[str, object] | None) -> str | None:
        if action not in self._REPOSITORY_SCOPED:
            return None
        if not isinstance(payload, Mapping):
            return "resource_scope_missing"
        repository = payload.get("repository")
        if not isinstance(repository, str) or not repository.strip():
            return "repository_scope_missing"
        if not self.allowed_repositories:
            return "no_repository_scope_configured"
        if repository not in self.allowed_repositories:
            return "repository_out_of_scope"
        if action in self._BRANCH_REQUIRED:
            branch = payload.get("branch")
            if not isinstance(branch, str) or not branch.strip():
                return "branch_scope_missing"
            if branch.startswith("/") or "\\" in branch or ".." in branch.split("/"):
                return "invalid_branch_reference"
            if action == Action.CREATE_ISOLATED_BRANCH.value and not branch.startswith(self.branch_namespace_prefix):
                return "branch_namespace_out_of_scope"
        return None

    def evaluate(self, action: str, *, payload_digest: str = "",
                 approval_token: str | None = None,
                 payload: Mapping[str, object] | None = None,
                 approval_verifier: ApprovalVerifier | None = None) -> PolicyResult:
        normalized = action.strip().lower() if isinstance(action, str) else ""
        scope_error = self._scope_error(normalized, payload)
        if scope_error:
            return PolicyResult(normalized, Decision.DENY,
                                f"Resource scope denied: {scope_error}.", self.POLICY_VERSION)
        if normalized in self._AUTO_ALLOWED:
            return PolicyResult(normalized, Decision.ALLOW,
                                "Configured low-risk allowlist and resource scope passed.",
                                self.POLICY_VERSION)
        if normalized in self._APPROVAL_REQUIRED:
            verifier = approval_verifier or self._approval_verifier
            verified = bool(verifier and approval_token and payload_digest
                            and verifier(approval_token, normalized, payload_digest))
            if verified:
                return PolicyResult(normalized, Decision.ALLOW,
                                    "Trusted verifier accepted exact action and payload approval.",
                                    self.POLICY_VERSION)
            return PolicyResult(normalized, Decision.APPROVAL_REQUIRED,
                                "Authenticated Owner approval for exact action and payload required.",
                                self.POLICY_VERSION)
        return PolicyResult(normalized, Decision.DENY,
                            "Unknown action; policy is fail-closed.", self.POLICY_VERSION)
