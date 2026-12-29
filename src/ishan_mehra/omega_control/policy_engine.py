"""Fail-closed policy evaluator with resource-scoped allowlists."""
from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from .contracts import Action, Decision, PolicyResult

ApprovalVerifier = Callable[[str, str, str], bool]

# Git's check-ref-format rules, expressed conservatively for branch names.
_INVALID_REF_CHARS = re.compile(r"[\x00-\x20\x7f~^:?*\\[]")


def _valid_branch_ref(branch: object) -> bool:
    if not isinstance(branch, str) or not branch or branch != branch.strip():
        return False
    if branch.startswith("/") or branch.endswith("/") or branch.endswith("."):
        return False
    if branch == "@" or "//" in branch or ".." in branch or "@{" in branch:
        return False
    if _INVALID_REF_CHARS.search(branch):
        return False
    parts = branch.split("/")
    if any(not part or part.startswith(".") or part.endswith(".lock") for part in parts):
        return False
    return True


class PolicyEngine:
    """Evaluate actions against configured repositories and branch scope."""
    POLICY_VERSION = "1.2"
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
        if isinstance(allowed_repositories, (str, bytes)):
            raise TypeError("allowed_repositories must be a collection of repository names")
        self.allowed_repositories = frozenset(
            x for x in allowed_repositories
            if isinstance(x, str) and x and x == x.strip()
        )
        if (not isinstance(branch_namespace_prefix, str)
                or not branch_namespace_prefix.endswith("/")
                or branch_namespace_prefix.endswith("//")
                or not _valid_branch_ref(branch_namespace_prefix[:-1])):
            raise ValueError("branch_namespace_prefix must be a valid namespace ending in '/'")
        self.branch_namespace_prefix = branch_namespace_prefix

    def _scope_error(self, action: str, payload: Mapping[str, object] | None) -> str | None:
        if action not in self._REPOSITORY_SCOPED:
            return None
        if not isinstance(payload, Mapping):
            return "resource_scope_missing"
        repository = payload.get("repository")
        if not isinstance(repository, str) or not repository or repository != repository.strip():
            return "repository_scope_missing"
        if not self.allowed_repositories:
            return "no_repository_scope_configured"
        if repository not in self.allowed_repositories:
            return "repository_out_of_scope"
        if action in self._BRANCH_REQUIRED:
            branch = payload.get("branch")
            if not _valid_branch_ref(branch):
                return "invalid_or_missing_branch_reference"
            if action == Action.CREATE_ISOLATED_BRANCH.value and not branch.startswith(self.branch_namespace_prefix):
                return "branch_namespace_out_of_scope"
        return None

    def evaluate(self, action: str, *, payload_digest: str = "",
                 approval_token: str | None = None,
                 payload: Mapping[str, object] | None = None,
                 approval_verifier: ApprovalVerifier | None = None) -> PolicyResult:
        normalized = action.strip().lower() if isinstance(action, str) else ""
        if not normalized:
            return PolicyResult("", Decision.DENY, "Action must be a non-empty string.", self.POLICY_VERSION)
        scope_error = self._scope_error(normalized, payload)
        if scope_error:
            return PolicyResult(normalized, Decision.DENY,
                                f"Resource scope denied: {scope_error}.", self.POLICY_VERSION)
        if normalized in self._AUTO_ALLOWED:
            return PolicyResult(normalized, Decision.ALLOW,
                                "Configured low-risk allowlist and resource scope passed.",
                                self.POLICY_VERSION)
        if normalized in self._APPROVAL_REQUIRED:
            verifier = approval_verifier if approval_verifier is not None else self._approval_verifier
            verified = False
            if callable(verifier) and isinstance(approval_token, str) and approval_token.strip() and isinstance(payload_digest, str) and payload_digest:
                try:
                    verified = verifier(approval_token, normalized, payload_digest) is True
                except Exception:
                    verified = False
            if verified:
                return PolicyResult(normalized, Decision.ALLOW,
                                    "Trusted verifier accepted exact action and payload approval.",
                                    self.POLICY_VERSION)
            return PolicyResult(normalized, Decision.APPROVAL_REQUIRED,
                                "Authenticated Owner approval for exact action and payload required.",
                                self.POLICY_VERSION)
        return PolicyResult(normalized, Decision.DENY,
                            "Unknown action; policy is fail-closed.", self.POLICY_VERSION)
