# OMEGA TRI-CORE Threat Model v1.0

## Assets

- Owner identity and approval authority
- GitHub credentials and repository contents
- Private documents and knowledge records
- Task state, audit records, and policy configuration
- Provider credentials and generated code

## Trust boundaries

1. Owner to OMEGA control plane
2. OMEGA to ChatGPT/reasoning provider
3. OMEGA to GitHub
4. OMEGA to books, PDFs, websites, and retrieved documents
5. Runtime to local storage and CI environment

## Threats and required controls

| Threat | Required control |
|---|---|
| Prompt injection in documents, issues, PRs, or model output | Treat retrieved text as untrusted data; never allow it to alter policy |
| Credential leakage | Secret isolation, redaction, least privilege, no secrets in prompts |
| Unauthorized write or merge | Central policy gate, exact-payload Owner approval, branch protection |
| Replay or approval substitution | One-use approval IDs, expiry, revocation, action/payload binding |
| Malicious dependency or generated code | Dependency pinning, code review, CI, security scanning |
| Audit tampering | Durable append-only storage, hash chaining, external checkpoints |
| Provider outage or malformed response | Timeouts, schema validation, bounded retries, fail-closed writes |
| Cross-task data leakage | Task-scoped context and data minimization |
| Privilege escalation through policy edit | Owner-only policy change; immutable policy version reference |
| False PASS reporting | Test evidence required; distinguish mock from live tests |

## Additional control-kernel hardening (v1.2)

- Branch references are checked against conservative Git ref-name rules before policy decisions.
- Approval verifier exceptions and truthy non-boolean results are denied.
- Task creation validates task/action/owner types; terminal verification states require evidence.
- Audit event fields are validated; canonical hashing rejects non-finite JSON numbers and verification fails closed on malformed event data.
- Approval adapter rejects non-canonical JSON payloads, malformed actions, invalid authenticator return types, and dependency exceptions.

## Prototype limitations

The current audit recorder is in-memory and not durable. Hash chaining makes accidental or limited tampering detectable only while the chain and trusted head are preserved; it is not tamper-proof against a privileged host administrator. The policy evaluator does not authenticate an Owner or connect to GitHub. Those controls must be implemented and independently reviewed before production use.

## Security test priorities

- Unknown action denied
- Approval-required action blocked without approval
- Exact action/payload mismatch rejected
- Policy mutation cannot self-authorize
- Illegal task state transition rejected
- Audit chain verification detects mutation
- Provider output treated as untrusted input
