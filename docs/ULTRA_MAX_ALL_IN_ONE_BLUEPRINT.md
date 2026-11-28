# ULTRA-MAX ALL-IN-ONE — Master Blueprint v1.0

Project home: Ishan Mehra  
Research/design foundation: PRIMORDIAL  
System profile: mobile-first, zero-budget, modular, evidence-first AI workbench  
Primary devices: Android phone and desktop browser/computer

## 1. Mission
Build a practical AI workbench that helps the owner plan, research, draft, analyze, create software, organize knowledge, and run approved workflows. It must distinguish between advice, generated artifacts, tested software, and external actions actually completed.

This is an orchestration/workbench project, not a claim that one new trained foundation model is being created. ChatGPT or another model may provide language reasoning when available; the project-owned code supplies workflows, records, validation, permissions, and user interface.

## 2. Non-negotiable constraints
- Budget target: ₹0. No paid API, subscription, hosting, or software dependency is required for the core prototype.
- Android-first UI; desktop browser support.
- Preserve all existing repository files and historical project work. Never delete or overwrite an existing file without explicit approval.
- New capabilities are added in new files/modules and reviewed before integration.
- External actions are deny-by-default and require explicit owner approval at the point of action.
- Never store passwords, access tokens, or API keys in source control, browser storage, logs, or reports.
- No claim of autonomous execution unless the action was actually performed and verified.
- Mark uncertain or unverified claims clearly.
- Separate Sanatan primary texts, translations, commentaries, interpretations, engineering analogies, hypotheses, and measured results. Do not present analogy as scientific equivalence or claim machine consciousness.

## 3. System layers
### A. User interface
A responsive Progressive Web App (PWA) designed for Android Chrome and desktop browsers. Initial version is static and local-first. Installability and offline caching are later gates, not assumed complete.

### B. Orchestration core
Receives a task, classifies it, selects modules, creates a plan, records approvals, validates outputs, and produces a result report. The existing deterministic Ishan Mehra core remains the foundation and is extended through new modules only after audit.

### C. Specialist modules
1. Business & Income: opportunity screening, customer/problem definition, offer design, unit economics, outreach drafts, sales tracking, and risk checks. Never promise earnings.
2. Research: question formulation, source register, source dates, claim/evidence ledger, uncertainty, and citation checks.
3. Developer: requirements, architecture, code generation assistance, tests, defect reports, and release notes.
4. Data & Analytics: CSV/Sheets-compatible data cleaning, calculations, KPI definitions, and reports.
5. Knowledge & Memory: user-approved notes, provenance, retention and deletion rules, export.
6. Automation: task templates and schedules; actual external actions require approval and a supported connector.
7. Creative: text, image prompts, content planning, and design briefs.
8. Audit & Safety: permissions, risk review, source quality, test status, and action logs.
9. Sanatan/PRIMORDIAL research: source-grounded textual research with strict separation between tradition, interpretation, and empirical science.

### D. Storage
Initial storage is exportable files and/or local SQLite when a Python runtime is available. Browser-only prototype must not imply secure server-side storage. Sensitive data is excluded by default.

### E. Model/provider adapters
Provider-neutral interface. The core prototype works without an API key. Optional free tiers or local models may be evaluated separately; free quotas, availability, licensing, and device requirements must be verified at implementation time. Never embed private API keys in a public PWA.

## 4. Standard task contract
Input → classify → plan → identify sources/tools → permission check → execute supported steps → validate → report → record approved metadata → next action.

Every task record should include:
- task_id, created_at, user_goal, module, inputs
- plan, assumptions, source references
- approval_required, approval_status
- actions_attempted, actions_completed, verification_evidence
- output, limitations, test_status, next_step

## 5. Permission model
Read-only actions may run when the connector grants access. Any message sending, publishing, purchasing, deleting, account changes, code deployment, or other consequential external action requires explicit approval. No hidden background actions. Approval is specific to the action and does not authorize unrelated future actions.

## 6. Mobile-first implementation strategy
Phase A: documentation, contracts, deterministic core tests.
Phase B: static responsive PWA shell with module navigation and local demo data.
Phase C: connect existing Python core through a local runtime or a separately reviewed free deployment option; do not assume Android can host a persistent backend.
Phase D: add read-only research/data adapters.
Phase E: add business workflows and exportable reports.
Phase F: add optional model adapters and user-approved automation.
Phase G: harden security, backup/export, accessibility, and cross-device behavior.

## 7. Quality gates
A gate passes only with:
- fresh, reproducible tests
- documented acceptance criteria
- security/privacy review
- known limitations
- no unexplained regression
- report with exact test commands and observed results
- rollback path

A configured CI workflow is not the same as a successful CI run. A locally mirrored test is not the same as a fresh checkout test.

## 8. Success measures
Track only measured values: test pass rate, unsupported-claim rate, citation completeness, task completion rate, approval violations (target zero), export/restore success, mobile usability defects, latency, and any model/API cost (target ₹0 for core).

## 9. Out of scope until separately approved
Unsupervised financial transactions, bulk messaging, scraping behind access controls, account/password handling, destructive file operations, physical robotics, claims of consciousness, and paid services.

## 10. Current truth
This blueprint defines the target architecture. It does not claim the full product exists. Current repository code is deterministic scaffolding and must be audited and tested before being described as production-ready.
