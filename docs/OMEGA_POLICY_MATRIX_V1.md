# OMEGA Policy Matrix v1.1

**Mode:** POLICY / allowlist with fail-closed default.
**Policy engine:** v1.2 — validates Git-compatible branch references and fails closed on verifier exceptions or non-boolean success values.
**Implementation status:** Resource scope enforced by PolicyEngine; real Owner authentication provider remains a host integration requirement.

| Action | Default decision | Required scope |
|---|---|---|
| read_repository | ALLOW | Exact configured repository |
| read_pull_request | ALLOW | Exact configured repository |
| read_ci_status | ALLOW | Exact configured repository |
| research | ALLOW | Public/approved sources; provenance required |
| propose_code | ALLOW | Proposal only; no external write |
| create_isolated_branch | ALLOW | Exact configured repository + omega/ branch namespace |
| run_tests | ALLOW | Approved CI/local test environment |
| create_draft_pull_request | APPROVAL_REQUIRED | Configured repository + source branch + exact approval |
| write_existing_branch | APPROVAL_REQUIRED | Configured repository + exact branch/payload approval |
| merge_pull_request | APPROVAL_REQUIRED | Configured repository + exact target/payload approval |
| deploy | APPROVAL_REQUIRED | Exact action/payload approval |
| change_policy | APPROVAL_REQUIRED | Policy cannot authorize its own expansion |
| change_identity_or_credentials | APPROVAL_REQUIRED | Sensitive security boundary |
| financial_action | APPROVAL_REQUIRED | No financial action without explicit prior approval |
| delete_or_overwrite | APPROVAL_REQUIRED | Destructive; exact target and payload required |
| unknown_action | DENY | Fail closed |

## Resource scope

Repository-backed actions must supply a repository field exactly matching one of the configured allowlisted repositories. Missing configuration, missing repository, or a mismatch is denied. Branch-bearing actions must provide a non-empty branch. New isolated branches must start with the configured OMEGA namespace prefix (default omega/); traversal-like references are denied. Existing-branch writes and merges remain approval-required.

## Owner authentication boundary

The adapter now requires an injected OwnerAuthenticator to grant or consume a consequential approval. The authenticator must return the authenticated Owner identity from a trusted host context. The included tests use a test double only; they do not prove real human authentication. No production authenticator or authentication ceremony is implemented in this repository yet. Direct calls to the low-level ledger grant method are trusted-caller operations and must not be exposed to an untrusted UI or agent.

## Approval requirements

An approval must be explicit, current, owner-authenticated, and bound to the exact action and payload digest. Approval for one payload does not authorize a modified payload. Expired, revoked, replayed, or mismatched approvals are invalid.

## Security limitations

Privacy redaction rules are heuristic patterns for common credential labels and formats. They are not a complete secret scanner and must never be the only control for sending data to an external provider. Keep credentials out of prompts, apply data classification before routing, and use least-privilege provider credentials. A policy ALLOW is authorization only, not proof that an external action executed.
