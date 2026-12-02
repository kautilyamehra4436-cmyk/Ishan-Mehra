# Gate 1 — Authenticated Approval, Tool & Audit Control Plane

## Implemented
- PBKDF2-HMAC-SHA256 owner password hashes with per-owner random salts.
- Constant-time password digest comparison, persistent failed-login counters and temporary lockout.
- Short-lived process-local sessions with expiry and revocation.
- Approval creation, authorization, revocation and audit reads require a live session.
- Owner identity derives from the authenticated session; a caller-provided owner ID is not proof.
- Action-specific approvals bind exact canonical JSON payload digests; approvals expire, can be revoked and are one-use.
- TaskOrchestrator requires a live owner session and verifies the task plan's owner matches that session. Task-event reads are owner-scoped.
- ToolRegistry requires a live owner session before a registered handler can run.
- A side-effecting tool must use a consequential action requiring explicit approval.
- Handler exceptions are marked as execution-started with an uncertain outcome; callers must not blindly retry.
- Per-owner audit events are SHA-256 hash-chained. verify_audit_chain detects changed, removed or reordered records relative to the stored chain.

## Critical safety boundary
The ledger authorizes requests; it does not itself execute payments, purchases, transfers, messages, posts, shell commands, network requests or account changes. ToolRegistry can execute explicitly registered handlers after authorization. It is not an OS sandbox for malicious in-process code.

## Residual risks
- Session state is process-local and is cleared on restart.
- No production login/approval UI or hardened remote identity boundary is connected.
- Python code running inside the same trusted process or a host administrator can bypass application-level controls.
- Tool registration is a trusted-code operation; no signed plugin manifest or OS process sandbox is implemented.
- The audit hash chain is tamper-evident, not tamper-proof. A host administrator able to rewrite the database can recompute the chain; an external immutable anchor is not implemented.
- A handler may partially perform an external side effect before raising; outcome is uncertain.

## Verification
Current PR-head CI must pass Python 3.11, 3.12 and 3.13. Production login/UI, device, sandbox and independent penetration tests remain separate acceptance gates.
