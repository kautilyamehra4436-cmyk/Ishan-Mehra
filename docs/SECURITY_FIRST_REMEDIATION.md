# Security First Remediation — Owner Authentication, Memory and Tool Boundaries

## Scope
Branch: security/first-pass-hardening
Base: main
No changes to main; no existing files deleted; no merge performed.

## Implemented in this branch
- Gate 11: generic credential redaction, secret-only prompt blocking and provider-boundary adversarial tests.
- Gate 1: PBKDF2-HMAC-SHA256 password hashing, per-owner salts, constant-time checks, persistent failed-login lockout, expiring process-local sessions and revocation.
- ApprovalLedger: valid owner session required for grant, authorize, revoke and owner-scoped audit reads. Caller-supplied owner IDs are not authority.
- Audit integrity: per-owner SHA-256 event chain with verification and tamper-detection tests; this is tamper-evident, not tamper-proof.
- Consolidated gate-by-gate findings and blockers are recorded in LEGENDARY_SECURITY_AUDIT_MATRIX.md.
- TaskOrchestrator: session required for plan execution/dry-run and event reads; plan owner must match the authenticated principal.
- ToolRegistry: session required before handler invocation; side-effecting tools must use consequential actions. Handler exceptions report uncertain outcome to prevent unsafe automatic retries.
- Gate 2: PersistentMemory requires a valid session matching the owner ID for reads, writes, export and restore.
- Gate 5: research source/claim/evidence operations require a valid owner session; each research database is bound to its first authenticated owner.
- Gate 6: knowledge ingestion, reads, review and claim decisions require a valid owner session; each knowledge database is bound to its first authenticated owner.
- Gate 7: public-source-to-knowledge ingestion carries the owner session; fetched content remains unapproved.
- Gate 8: cross-source evidence registration, linking and verification require a valid owner session; both metadata and research databases are owner-bound.
- Gate 9: candidate database is owner-bound; candidate reads, matching, extraction and review require a valid session. Prompt-injection source text is explicitly treated as untrusted data.
- Quality manifest: gate count is derived from the manifest instead of hard-coding ten gates.

## Verification
Latest full CI run: [GitHub Actions run 46941364206](https://github.com/kautilyamehra4436-cmyk/Ishan-Mehra/actions/runs/46941364206). Python 3.11, 3.12 and 3.13 each reported 131 passed tests. The 11-gate structural quality audit, compileall and CLI self-check passed. This run includes audit-chain migration, concurrent approval replay, Gate 5/8 owner binding and memory/prompt-injection regressions.

## Residual risks / not yet Legendary PASS
- The local authentication primitive is not wired to a production login/approval UI or a hardened remote identity boundary.
- Sessions are process-local; process restart requires re-authentication.
- SQLite databases are not encrypted at rest; host ACLs and backup/restore drills are not implemented.
- The simple legacy memory.py store is separate and not covered by the authenticated PersistentMemory API.
- Python plugins/handlers run in-process; there is no OS-level sandbox or signed plugin manifest.
- The audit chain detects ordinary record tampering but cannot resist a host administrator who can rewrite the database and recompute hashes.
- Regex-based secret detection is not complete DLP. Encoded secrets, screenshots, files and contextual personal data may evade it.
- Independent penetration testing, mobile device testing and production deployment testing have not been completed.
- No live revenue, autonomous 24×7 operation or production-grade service availability is claimed.

## Security PASS rule
No full Security or Legendary PASS is claimed until the current PR head passes the Python 3.11/3.12/3.13 CI matrix, residual high-risk items are fixed or explicitly accepted by the owner, and production UI/device/deployment tests are completed.
