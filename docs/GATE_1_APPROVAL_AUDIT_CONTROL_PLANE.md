# Gate 1 — Authenticated Approval & Audit Control Plane

## Implemented in this increment
- SQLite-backed approval ledger.
- PBKDF2-HMAC-SHA256 owner password hashes with per-owner random salts.
- Constant-time password digest comparison.
- Persistent failed-login counters and temporary lockout.
- Short-lived, process-local bearer sessions with expiry and revocation.
- Approval creation, authorization, revocation and audit reads require a valid session.
- Owner identity is derived from the authenticated session; a caller-provided \`owner_id\` string is not accepted as proof.
- Action-specific approval bound to an exact canonical JSON payload digest.
- Expiry, revocation and one-time consumption.
- Deny-by-default for unknown actions.
- Emergency stop overrides the low-risk allowlist.
- Audit reads are scoped to the authenticated owner.

## Critical safety boundary
This module only decides whether a request is authorized. It does **not** execute payments, purchases, transfers, messages, posts, shell commands, network requests or account changes.

The repository now contains a local authentication primitive, but it does not yet contain a production login/approval UI or a hardened remote identity boundary. Password collection must happen locally and secrets must never enter Git, logs, prompts or frontend bundles. Sessions are cleared when the process restarts. Malicious Python code running inside the same trusted process or a host administrator can bypass application-level controls.

## Test coverage
- wrong password, unknown owner, duplicate owner registration and password hashing;
- failed-login lockout;
- session expiry and revocation;
- forged session and arbitrary owner-id rejection;
- exact financial approval and one-time use;
- payload and cross-owner mismatch;
- expired and revoked approval;
- owner-scoped audit reads;
- emergency stop;
- allowlisted read-only action is still not executed;
- invalid TTL rejection.

## Required next verification
Run the complete CI matrix on Python 3.11, 3.12 and 3.13, inspect all logs, and complete independent review. Unit tests alone do not establish production security.

~~~bash
python -m pip install -e ".[dev]"
pytest -q
~~~

A full Gate 1 Security PASS is not claimed until CI, UI-boundary and deployment tests are complete.
