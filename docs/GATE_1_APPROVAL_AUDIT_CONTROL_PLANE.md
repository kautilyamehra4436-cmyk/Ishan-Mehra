# Gate 1 — Approval & Audit Control Plane

## Implemented in this increment
- SQLite-backed approval ledger.
- Action-specific approval bound to exact JSON payload digest.
- Owner binding, expiry, revocation and one-time consumption.
- Deny-by-default for unknown actions.
- Emergency stop overrides even low-risk allowlisted actions.
- Append-only application-level audit events for allow and deny decisions.

## Critical safety boundary
This module only decides whether a request is authorized. It does **not** execute payments, purchases, transfers, messages, posts, shell commands, network requests or account changes.

The caller must authenticate the owner and obtain an explicit confirmation before invoking `ApprovalLedger.grant()`. The current repository does not yet contain a production authentication/approval UI, a real payment adapter, or an external action executor. Therefore this commit does not enable unattended financial activity.

## Test coverage added
- unknown action denial and audit record;
- exact financial approval and one-time use;
- payload and owner mismatch;
- expired and revoked approval;
- emergency stop;
- allowlisted read-only action is still not executed;
- invalid TTL rejection.

## Local verification
Run from repository root:

~~~bash
python -m pip install -e ".[dev]"
pytest -q
~~~

A successful local run is not claimed by this document until tests are actually executed in CI or a local environment.
