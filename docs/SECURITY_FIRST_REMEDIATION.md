# Security First Remediation — Owner Authentication, Memory and Tool Boundaries

## Scope
Branch: \`security/first-pass-hardening\`
Base: \`main\`
No changes to \`main\`; no existing files deleted; no merge performed.

## Implemented in this branch
- Gate 11: generic credential redaction, secret-only prompt blocking and provider-boundary adversarial tests.
- Gate 1: PBKDF2-HMAC-SHA256 password hashing, per-owner salts, constant-time checks, persistent failed-login lockout, expiring process-local sessions and revocation.
- ApprovalLedger: valid owner session required for grant, authorize, revoke and owner-scoped audit reads. Caller-supplied owner IDs are not authority.
- TaskOrchestrator: session required for plan execution/dry-run and event reads; plan owner must match the authenticated principal.
- ToolRegistry: session required before handler invocation; side-effecting tools must use consequential actions. Handler exceptions are marked as executed with uncertain outcome to prevent unsafe automatic retries.
- Gate 2: PersistentMemory requires a valid session matching the owner ID for reads, writes, export and restore.
- Gate 6: knowledge ingestion, reads, review and claim decisions require a valid owner session; each knowledge database is bound to its first authenticated owner.
- Gate 7: public-source-to-knowledge ingestion now carries the owner session; fetched content remains unapproved.
- Gate 9: candidate extraction, passage matching and review use the authenticated session when accessing Gate 6 records.
- Quality manifest: gate count is derived from the manifest instead of hard-coding ten gates.

## Latest verified CI checkpoint
The last completed full CI run before the most recent knowledge-read hardening reported 123 passed on Python 3.11, 3.12 and 3.13. The current head must be re-run after the latest commits; do not treat an earlier green run as proof for newer code.

## Residual risks / not yet Legendary PASS
- The local authentication primitive is not wired to a production login/approval UI or a hardened remote identity boundary.
- Sessions are process-local; process restart requires re-authentication.
- SQLite databases are not encrypted at rest; host ACLs, backup/restore drills and tamper-resistant audit are not implemented.
- The simple legacy \`memory.py\` store is separate and not covered by the authenticated PersistentMemory API.
- ClaimExtractionEngine's own candidate-record database and all internal plugin/handler code are not an OS-isolated sandbox.
- Regex-based secret detection is not complete DLP. Encoded secrets, screenshots, files and contextual personal data may evade it.
- Prompt-injection and memory-poisoning protections need a dedicated adversarial test suite across all external-content paths.
- No Android device test, production deployment test, independent penetration test, or external security review has been completed.
- No live revenue, autonomous 24×7 operation, or production-grade service availability is claimed.

## Security PASS rule
No full Security or Legendary PASS is claimed until the current PR head passes the Python 3.11/3.12/3.13 CI matrix, all residual high-risk items are either fixed or explicitly accepted by the owner, and production UI/device/deployment tests are completed.
