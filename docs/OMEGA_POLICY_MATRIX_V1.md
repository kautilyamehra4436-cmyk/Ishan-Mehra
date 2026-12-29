# OMEGA Policy Matrix v1.0

**Mode:** POLICY / allowlist with fail-closed default.

| Action | Default decision | Notes |
|---|---|---|
| read_repository | ALLOW | Read-only, approved repository scope |
| read_pull_request | ALLOW | Read-only metadata and review state |
| read_ci_status | ALLOW | Read-only workflow status/log metadata |
| research | ALLOW | Public/approved sources; provenance required |
| propose_code | ALLOW | Proposal only; no external write |
| create_isolated_branch | ALLOW | Only in configured repository and reserved OMEGA namespace |
| run_tests | ALLOW | Approved CI/local test environment |
| create_draft_pull_request | APPROVAL_REQUIRED | Can create an externally visible review artifact |
| write_existing_branch | APPROVAL_REQUIRED | Exact path and payload approval |
| merge_pull_request | APPROVAL_REQUIRED | Protected operation |
| deploy | APPROVAL_REQUIRED | Production-impacting operation |
| change_policy | APPROVAL_REQUIRED | Policy cannot authorize its own expansion |
| change_identity_or_credentials | APPROVAL_REQUIRED | Sensitive security boundary |
| financial_action | APPROVAL_REQUIRED | No financial action without explicit prior approval |
| delete_or_overwrite | APPROVAL_REQUIRED | Destructive; exact target and payload required |
| unknown_action | DENY | Fail closed |

## Approval requirements

An approval must be explicit, current, owner-authenticated, and bound to the exact action and payload digest. Approval for one payload does not authorize a modified payload. Expired, revoked, replayed, or mismatched approvals are invalid.

## Scope constraints

Allowlisted operations are still limited by repository, branch namespace, resource limits, data classification, and tool permissions. An allow decision from this prototype is not a substitute for connector authentication or GitHub branch protection.
