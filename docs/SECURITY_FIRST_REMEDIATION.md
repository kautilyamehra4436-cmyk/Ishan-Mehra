# Security First Remediation — Authentication and Credential Hardening

## Scope
Branch: \`security/first-pass-hardening\`
Base: \`main\`
Policy: no changes to \`main\`; no existing files deleted; no merge performed.

## Confirmed CI findings
The latest available main-branch CI run failed 3 tests (95 passed):
1. The generic \`token=...\` regression remained unfixed on main.
2. The system-quality test still hard-coded a 10-gate count after Gate 11 was added.
3. The quality-manifest test still expected only Gates 1–10.

The first failure is addressed in the branch's Gate 11 privacy guard. The two stale tests are updated to derive the gate count from the manifest and validate a contiguous sequence.

## Authentication remediation
- Added \`OwnerAuthenticator\`: PBKDF2-HMAC-SHA256 password hashing, random salts, constant-time digest comparison, persistent failed-attempt lockout, short-lived process-local sessions, and session revocation.
- Changed \`ApprovalLedger\` to require a configured authenticator and a valid session token for approval creation, authorization, revocation, and audit reads.
- The ledger derives owner identity from the authenticated session; caller-supplied \`owner_id\` is no longer an authority credential.
- Added adversarial tests for forged sessions, arbitrary owner IDs, cross-owner approvals, replay, expiry, revocation, lockout, and owner-scoped audit access.
- Consequential actions remain authorization-only; no payment, message, publication, account change, or deletion is executed by this module.

## Security limitations that remain
- Session state is process-local and is cleared on restart; the owner must authenticate again.
- This module is not yet wired to a production UI/API authentication boundary. A caller must safely collect the password locally; no password or session token belongs in Git, logs, prompts, or frontend bundles.
- Python code running inside the same trusted process can bypass application-level controls. This is not a sandbox against malicious in-process plugins or host administrators.
- Regex-based credential detection is not complete DLP. Encoded secrets, screenshots, files, and contextual personal data may evade it.
- SQLite audit rows are owner-scoped but not tamper-proof against a process or host administrator.
- Android-device testing, backup/restore drills, independent penetration testing, and full PR CI are still required.

## Verification required before any Security PASS
1. Full pytest suite on Python 3.11, 3.12 and 3.13 on the PR head.
2. Confirm Gate 11 privacy regression and the two stale quality tests pass.
3. Run owner-authentication and approval adversarial tests.
4. Review every changed file and dependency/security finding.
5. Complete prompt-injection, memory-poisoning, tool-permission, DLP, and audit-integrity tests.
6. Verify mobile deployment and the real password-entry/session boundary.

No Legendary PASS is claimed by this document. Passing unit tests do not establish production security.
