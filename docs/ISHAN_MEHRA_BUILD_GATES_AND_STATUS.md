# ISHAN MEHRA — Build Gates, Dependency Map & Live Status
## Execution control document v1.0

**Architecture reference:** ISHAN_MEHRA_LEGENDARY_MASTER_ARCHITECTURE_HI.md  
**Branch:** main  
**Rule:** preserve existing files; add new modules first; no destructive edits without explicit owner approval.

## 1. Dependency map

~~~text
PROJECT CONSTITUTION
        |
OWNER IDENTITY + AUTHORITY + APPROVAL CONTRACT
        |
TASK / EVENT DATA CONTRACTS
        |
        +---------------------+
        |                     |
MEMORY + KNOWLEDGE       TOOL REGISTRY
        |                     |
        +----------+----------+
                   |
       DETERMINISTIC ORCHESTRATOR
                   |
        +----------+-----------+
        |          |           |
     RESEARCH   BUSINESS   PERSONAL OPS
        |          |           |
        +----------+-----------+
                   |
     VERIFICATION + AUDIT + SAFETY
                   |
          MOBILE CONTROL PANEL
                   |
       BOUNDED AUTOMATION / 24x7 HOST
~~~

**Dependency rule:** no agent or external-action adapter before deterministic permission gate, task contract and audit event contract exist.

## 2. Gate acceptance matrix

| Gate | Deliverable | Must pass before |
|---|---|---|
| G0 | fresh baseline audit, tests, CI evidence | core integration |
| G1 | constitution, task schema, permissions, audit event | agent execution |
| G2 | memory provenance, export/restore | long-running tasks |
| G3 | orchestrator, planner, routing, recovery | specialist modules |
| G4 | tool registry, read-only research adapters | browser automation |
| G5 | mobile control panel and approval inbox | owner-facing rollout |
| G6 | business validation and unit economics pilot | revenue scale-up |
| G7 | communication adapters and send approval | outbound communication |
| G8 | multi-agent sandbox and independent review | parallel agents |
| G9 | always-on runtime, health checks, backup, alerts | 24x7 claims |
| G10 | benchmarked self-improvement and rollback | capability expansion |

## 3. Status vocabulary

- **NOT STARTED:** no implementation evidence.
- **IN PROGRESS:** work underway; no pass claim.
- **BLOCKED:** dependency or evidence missing.
- **PASS:** acceptance criteria passed with reproducible evidence.
- **PARTIAL:** some criteria passed; remaining criteria explicit.
- **NOT VERIFIED:** feature may exist, but behavior has not been tested in current gate.

## 4. Initial status snapshot

| Area | Status | Evidence / limitation |
|---|---|---|
| Repository identity | PASS | Existing audit identifies Ishan-Mehra / main |
| Existing deterministic scaffold | PARTIAL | Existing docs and code history; fresh checkout test still required |
| Gate 0 baseline | PARTIAL | Prior audit lists 19 paths; hosted CI and fresh checkout were not confirmed there |
| 60-module architecture | DESIGN | Defined in architecture document; not implemented as 60 modules |
| Owner approval model | DESIGN / PARTIAL | Existing safety scaffold documented; authenticated approval workflow not proven |
| Persistent memory | PARTIAL | Existing SQLite memory/knowledge work documented; export/restore needs test |
| Mobile PWA | NOT STARTED | Not present in prior inspected repository tree |
| Browser/search adapters | NOT STARTED | Not present in prior inspected tree |
| Revenue workflow | DESIGN | No live revenue or customer result claimed |
| 24x7 runtime | NOT STARTED | No always-on runtime or uptime evidence |
| Self-improvement | DESIGN | Candidate evaluation and human-reviewed integration only |

## 5. First implementation sprint — Safe control plane

1. Add project constitution as machine-readable and human-readable contract.
2. Add versioned task schema.
3. Add permission tiers and action-specific approval records.
4. Add append-only action event records.
5. Add unit tests for deny-by-default behavior.
6. Run full tests from a fresh clone.
7. Capture hosted GitHub Actions result.
8. Publish Gate 1 report only after evidence is available.

### Definition of done
- tests run from clean checkout;
- approval bypass tests fail safely;
- revoked/expired approval is rejected;
- audit event is created for allowed and denied actions;
- no secrets or private user data committed;
- existing tests remain green;
- exact commands and observed output recorded.

## 6. Operational safeguards
- hard stop switch accessible to owner;
- per-agent permissions and quotas;
- bounded retries and timeouts;
- no autonomous payments or purchases;
- no messages or public posts without action-specific approval;
- no legal/contractual commitments without explicit approval;
- no credential collection in chat or source control;
- tool output treated as untrusted data;
- incident log and recovery procedure.

## 7. Update protocol

For every future commit:
1. inspect current repository state;
2. add new files or make only explicitly authorized edits;
3. run relevant tests;
4. record commit SHA and exact paths;
5. update status only with evidence;
6. never label a gate PASS without test evidence.
