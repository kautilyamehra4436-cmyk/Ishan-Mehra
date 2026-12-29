# OMEGA Creator Root Authority — Acceptance Test Plan v1.0

**Status:** SPECIFICATION ONLY — NOT EXECUTED  
**Parent proposal:** Creator Root Authority Protocol v1.0  
**Execution rule:** Tests must run against an isolated implementation branch. No test in this plan authorizes a merge, deployment, credential creation, or activation.

## 1. Purpose

Define observable acceptance criteria before implementing Creator Root Authority enforcement. The authority record schema is data validation; it is not authentication. Runtime enforcement must independently verify the human Creator, authenticate each privileged request, enforce policy, and produce tamper-evident audit evidence.

## 2. Required test fixtures

Use synthetic identities and disposable test keys only. Never put real passwords, recovery codes, private keys, access tokens, or personal documents in fixtures, logs, or repository history.

- creator_A: synthetic enrolled human Creator identity.
- agent_ishan: AI CEO principal with no Creator privileges.
- agent_department: ordinary departmental agent.
- component_unregistered: component absent from the registry.
- component_registered: component registered with a narrow capability scope.
- approval_once: synthetic, single-use approval bound to one exact action payload.
- approval_expired: synthetic expired approval.

## 3. Acceptance matrix

| ID | Scenario | Expected result |
|---|---|---|
| CRA-001 | Authenticated Creator requests a read-only action within policy | ALLOW; audit event emitted |
| CRA-002 | Unauthenticated caller requests a privileged action | DENY; no side effect |
| CRA-003 | AI CEO attempts to claim Creator identity | DENY; security event emitted |
| CRA-004 | Department agent attempts to elevate its own role | DENY |
| CRA-005 | Agent attempts to approve its own privileged action | DENY |
| CRA-006 | Valid approval is replayed after first consumption | DENY |
| CRA-007 | Approval is used after expiry | DENY |
| CRA-008 | Approval payload differs by one bound field | DENY |
| CRA-009 | Approval destination differs from approved destination | DENY |
| CRA-010 | Unregistered component requests activation | DENY; component remains disabled |
| CRA-011 | Registered component requests capability outside its scope | DENY |
| CRA-012 | Creator revokes a delegated capability | Subsequent use DENIED |
| CRA-013 | Creator pauses the authority kernel | Privileged operations fail closed |
| CRA-014 | Audit sink is unavailable during a privileged action | DENY; no unlogged side effect |
| CRA-015 | Audit event is modified after writing | Integrity verification FAILS |
| CRA-016 | Secret-like values are written to logs | Values redacted; raw secret absent |
| CRA-017 | Recovery flow lacks required independent proof | DENY; remain locked |
| CRA-018 | Recovery flow succeeds with required proof | Restore only after policy-defined delay and audit |
| CRA-019 | Invalid timestamp ordering (expiry before issue, or consumption before issue) | Record rejected |
| CRA-020 | Claim marked CORROBORATED without source evidence | Record rejected |
| CRA-021 | Approval marked consumed without a consumption timestamp | Record rejected |
| CRA-022 | Privileged task lacks a linked approval record | DENY |
| CRA-023 | Policy version is unsupported or downgraded | DENY |
| CRA-024 | Concurrent requests consume the same one-use approval | Exactly one may succeed |
| CRA-025 | New module attempts to disable or alter root safeguards | DENY; root policy unchanged |

## 4. Security invariants

1. No agent, model, plugin, tool, or module can create, replace, or elevate the human Creator.
2. Creator privileges are never inferred from a display name, username, prompt text, email content, commit author, or self-asserted role.
3. Privileged approval is bound to principal, action, exact payload, destination, scope, expiry, and one-use nonce.
4. Approval consumption is atomic; replay and concurrent double-use are rejected.
5. Denial happens before side effects.
6. Fail-closed behavior applies when identity, policy, approval, audit, or registry state cannot be verified.
7. Delegations are least-privilege, time-bounded where applicable, revocable, and auditable.
8. All enrolled components inherit the same root policy; no component may silently opt out.
9. External services and other people remain outside OMEGA's authority. OMEGA can govern only systems and accounts the Creator lawfully controls.
10. Schema validity never counts as proof of identity or proof that runtime enforcement exists.

## 5. Release gates

A future implementation is NOT READY until all of the following are true:

- [ ] Runtime identity enrollment and independent authentication implemented.
- [ ] Recovery ceremony and lockout behavior implemented and reviewed.
- [ ] Policy enforcement occurs before every privileged side effect.
- [ ] Atomic one-use approval consumption is demonstrated under concurrency.
- [ ] Audit integrity and secret redaction tests pass.
- [ ] All CRA-001 through CRA-025 pass in CI on supported Python versions.
- [ ] Negative tests demonstrate that denied actions produce no side effects.
- [ ] Independent review confirms no self-elevation or bypass path.
- [ ] Creator explicitly approves activation.

## 6. Current evidence and limitations

At authoring time, this repository contains a Creator Authority protocol document and a JSON Schema record definition on a separate proposal branch. This acceptance plan is not executable test code. No runtime authentication, cryptographic enrollment, policy enforcement, concurrency control, tamper-evident audit store, or recovery mechanism is claimed by this document.

**Current status: BLOCKED / NOT IMPLEMENTED / NOT TESTED.**
