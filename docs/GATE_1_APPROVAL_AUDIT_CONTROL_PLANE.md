# Gate 1 — Authenticated Approval, Tool & Audit Control Plane

## Implemented
- PBKDF2-HMAC-SHA256 owner password hashes with per-owner random salts.
- Constant-time password digest comparison, persistent failed-login counters and temporary lockout.
- Short-lived process-local sessions with expiry and revocation.
- Approval creation, authorization, revocation and audit reads require a live session.
- Owner identity derives from the authenticated session; a caller-provided owner ID is not proof.
- Action-specific approvals bind exact canonical JSON payload digests; approvals expire, can be revoked and are one-use.
- Audit reads are scoped to the authenticated owner.
- TaskOrchestrator requires a live owner session and verifies the task plan's owner matches that session. Task-event reads are owner-scoped.
- ToolRegistry requires a live owner session before a registered handler can run.
- A tool marked as side-effecting must use a consequential action that requires explicit approval.
- Handler exceptions are reported as executed with an uncertain outcome, because partial side effects may have occurred.

## Critical safety boundary
This code authorizes requests and runs only explicitly registered Python handlers. It does not provide a production login UI, secure password-entry interface, hardened remote identity boundary, or an isolated sandbox for untrusted in-process plugins. The approval ledger itself never executes financial or external actions.

## Residual risks
- Session state is process-local and is cleared on restart.
- Python code running inside the same trusted process or a host administrator can bypass application-level controls.
- Tool registration is a trusted-code operation; no signed plugin manifest or OS process sandbox is implemented.
- SQLite audit rows are owner-scoped but not tamper-proof against a process or host administrator.
- A handler may partially perform an external side effect before raising; callers must not blindly retry an uncertain failure.

## Verification
The CI matrix on the current PR head must pass Python 3.11, 3.12 and 3.13. Production login/UI, device, sandbox and independent penetration tests remain separate acceptance gates.
