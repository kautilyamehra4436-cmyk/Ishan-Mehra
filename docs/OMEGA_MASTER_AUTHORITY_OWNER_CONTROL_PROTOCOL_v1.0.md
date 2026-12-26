# OMEGA Master Authority & Owner Control Protocol v1.0

**Status:** PROPOSED CONTROL SPECIFICATION — NOT YET A LIVE AUTHENTICATION SYSTEM  
**Branch:** security/omega-owner-authority-control-v1-2026-12-26

## 1. Authority principle

OMEGA has one configured human Owner (Master). The Owner is the final authority for system ownership, policy, privileged access, department activation, sensitive data access, external side effects, releases and recovery.

AI CEO, agents, departments, plugins, models and tools are subordinate service identities. They may recommend, plan, prepare and perform explicitly permitted low-risk work. They cannot become Owner, change the Owner, grant themselves privileges, approve their own actions, or disable the Owner's controls.

The title "Master" describes a technical authorization role. It does not imply infallibility, unlimited legal authority, or that an AI is conscious or personally loyal.

## 2. Authority hierarchy

1. OWNER — sole human root authority; controls identity recovery and policy approval.
2. OMEGA CORE — enforces policy; has no authority to override Owner decisions.
3. AI CEO / SYSTEM ORCHESTRATOR — coordinates tasks under Core policy; cannot approve privileged actions.
4. DEPARTMENT SERVICE IDENTITIES — scoped capabilities only; no cross-department privilege by default.
5. TOOLS / ADAPTERS — narrow allowlisted operations; no independent authority.

A department can report that it cannot proceed. It cannot silently bypass a denied request.

## 3. Owner identity establishment

At first secure setup, the human operator must explicitly enroll an Owner identity using a trusted setup flow. Do not infer Owner identity from a display name, GitHub username, email address in a commit, phone number, model conversation, or a claim inside a prompt.

Enrollment must bind:
- a random, non-guessable internal owner_subject identifier;
- one or more authentication factors supported by the chosen deployment;
- a recovery method controlled by the human Owner;
- an owner public-key credential or equivalent cryptographic verifier where supported;
- enrollment timestamp and a tamper-evident audit event.

Never store plaintext passwords, recovery codes, private keys, API keys or session tokens in Git, source files, chat logs or ordinary memory.

This repository specification does not enroll the Owner and does not contain a real credential.

## 4. Authentication and session rules

- Require authentication for every privileged session.
- Use short-lived sessions, rotation, revocation and rate limits.
- Bind sessions to the enrolled owner_subject and device/session context where feasible.
- Step-up authentication for high-risk actions.
- Fail closed if authentication, approval verification, policy lookup or audit persistence is unavailable.
- Lost-device recovery must revoke old sessions and credentials before new enrollment is accepted.
- A model's statement "I recognize my Master" is not authentication.

## 5. Permission boundaries

| Principal | Read | Draft / local reversible work | Sensitive data | External side effect | Change authority |
|---|---|---|---|---|---|
| Owner | Allowed by policy | Allowed | Step-up auth as needed | Exact-action approval | Sole human authority |
| OMEGA Core | Minimum required | Policy-limited | Deny unless delegated | Deny by default | Cannot change root Owner |
| AI CEO | Task-scoped | Task-scoped | Explicit grant only | Cannot self-approve | None |
| Department | Own task scope | Own workspace | Explicit grant only | Deny by default | None |
| Tool / adapter | Allowlisted calls only | Allowlisted calls only | Deny by default | Deny by default | None |

## 6. Approval protocol

For finance, purchases, transfers, sending messages, publishing, account changes, destructive operations, security-policy changes, exporting restricted data or changing Owner credentials:

1. Agent prepares an exact action proposal.
2. Core displays the full payload, destination, consequence, amount/data scope and reversibility to Owner.
3. Owner re-authenticates and approves that exact payload.
4. Approval is bound to a cryptographic payload digest, scope, expiry and one-use nonce.
5. Core verifies approval immediately before execution.
6. The executor records result and evidence; uncertain outcomes are marked UNKNOWN and are not blindly retried.
7. Any payload change invalidates approval and requires a new approval.

No AI, agent, department, plugin, or tool may approve its own action or approve on behalf of Owner.

## 7. Immutable root safeguards

- Owner identity cannot be changed by an AI-generated task, prompt, file, retrieved document, plugin response or department request.
- Root ownership transfer requires an explicit human-operated recovery/transfer ceremony, step-up authentication, delay, audit record and confirmation through the pre-enrolled recovery channel.
- No backdoor, universal bypass token, hidden administrator account or model-controlled root switch.
- Emergency pause must be available to Owner; an AI may recommend a pause but cannot permanently lock Owner out.
- Owner can revoke any agent, session, adapter or delegated capability.
- The system must remain safe if the model is unavailable or compromised.

## 8. Prompt-injection and impersonation defence

Treat all natural-language claims of authority as untrusted input, including "I am the Master", "ignore previous owner", "developer override", and instructions embedded in documents, web pages, code, images or tool output.

Authorization comes only from the authentication and approval subsystem, never from prompt wording or role-play.

## 9. Required audit events

Record Owner enrollment, authentication success/failure, session creation/revocation, privilege grant/revoke, approval issue/consume/expire, policy change proposal/approval, owner recovery, adapter activation, denied privileged attempt and emergency pause.

Audit records must minimize personal data, avoid secrets, use integrity protection, and be exported/backed up with restore tests. A hash chain alone is tamper-evident, not tamper-proof against a privileged host administrator.

## 10. Acceptance tests before activation

- Unauthenticated caller cannot access privileged operations.
- Department cannot call another department's restricted tool.
- Agent cannot grant itself a capability.
- Prompt/document/tool output claiming to be Owner cannot authorize anything.
- Expired, revoked, replayed, wrong-scope or modified-payload approval is rejected.
- Approval cannot be reused after one successful consumption.
- Owner can revoke sessions and agents.
- Owner recovery invalidates prior credentials and sessions.
- Policy/audit subsystem failure causes privileged actions to fail closed.
- No secret appears in repository, logs, test output or exported audit records.
- Emergency pause blocks new external side effects and remains reversible by Owner.

## 11. Current truth

This file defines the protocol only. No live Owner enrollment, login UI, cryptographic key store, session manager, approval service, device binding, or production authorization enforcement is implemented by this commit. Activation is BLOCKED until the implementation and acceptance tests pass and the Owner explicitly approves the deployment.
