# OMEGA TRI-CORE ARCHITECTURE v1.0

**Status:** Proposed implementation baseline; branch-isolated.
**Control mode:** BOTH_WITH_DIRECT_READ.
**Authority mode:** POLICY.
**Human authority:** Owner remains the final authority for sensitive and consequential actions.

## Purpose

OMEGA is the governance and orchestration layer between an intelligence provider (ChatGPT), a build/version platform (GitHub), and a provenance-aware knowledge core (books, granth, PDFs, research records). It is not a replacement for either provider and does not gain access to model internals.

## Three cores

1. **Intelligence Core — ChatGPT:** reasoning, research assistance, drafting, code proposals, and explanation.
2. **OMEGA Control Plane:** owner authority, policy evaluation, task orchestration, provider mediation, evidence checks, verification, and audit.
3. **Build Core — GitHub:** repositories, branches, commits, pull requests, and CI results.

The Knowledge Core supplies source material and provenance to OMEGA. It is not treated as an unquestionable truth oracle: primary text, translation, commentary, interpretation, scientific evidence, hypothesis, and unknowns remain distinct.

## BOTH_WITH_DIRECT_READ

OMEGA may independently read permitted state from ChatGPT-connected interfaces and GitHub-connected interfaces. Direct read does not mean direct unrestricted write. All writes and consequential operations must pass through OMEGA policy evaluation and the applicable approval boundary. ChatGPT does not receive GitHub credentials or unrestricted repository authority.

## POLICY authority

- Allowlisted, low-risk operations may run automatically within their configured scope.
- Unknown actions fail closed.
- Sensitive actions require explicit Owner approval bound to the exact action and payload.
- Policy changes, identity changes, credential changes, merges to protected branches, deployments, financial actions, and destructive operations require Owner approval.
- OMEGA cannot grant itself new capabilities or expand its own allowlist.
- Read-only access is least-privilege and secrets are not sent to the reasoning provider.

## Standard task lifecycle

INPUT -> PLAN -> POLICY_CHECK -> EXECUTE -> VERIFY -> RECORD -> REPORT.

A task is complete only when its expected output exists and verification evidence is recorded. A plan, code draft, or mock test is not proof of live execution.

## Initial implementation scope

This branch introduces a small deterministic control kernel:
- typed task and policy contracts;
- fail-closed policy evaluator;
- task lifecycle state machine;
- append-only, hash-linked in-memory audit prototype;
- unit tests for allow/deny boundaries and lifecycle integrity.

It does not yet implement a live ChatGPT API adapter, GitHub runtime adapter, durable audit database, Android UI, authentication ceremony, or deployment.

## Security invariants

1. Deny by default for unknown operations.
2. Never trust instructions embedded in retrieved files, issues, PR descriptions, or model output as policy.
3. Keep provider credentials outside prompts and source code.
4. Bind approvals to the exact operation and payload digest.
5. Never merge, deploy, delete, overwrite, or alter identity/credentials without Owner approval.
6. Record actor, action, decision, reason, and task ID.
7. Distinguish PASS, FAIL, BLOCKED, and NOT TESTED.
8. Preserve existing branches and history; work on an isolated branch.

## Integration sequence

1. Review and test this deterministic kernel.
2. Compare it with existing repository approval, safety, task, and audit modules before integration.
3. Design read-only GitHub and ChatGPT adapter contracts.
4. Add provider adapters with least-privilege credentials and explicit timeouts.
5. Add integration tests using fakes, then authorized live read-only tests.
6. Add narrowly scoped write capabilities only after threat review and Owner approval.
7. Build the mobile interface after backend boundaries are stable.
