# Gate 3 — Intelligence Orchestrator & Task Execution Kernel

## Implemented
- Explicit task and plan data structures with unique IDs and dependency validation.
- Deterministic dependency ordering through the existing RITA topological sorter.
- Dry-run by default; execution must be explicitly requested.
- Explicit handler registry; unregistered actions are blocked.
- Every requested execution passes through Gate 1 ApprovalLedger.
- Unknown/consequential actions remain denied by default; exact one-use owner approval is required for consequential actions.
- Emergency stop is passed to the approval control plane.
- Dependency failures block downstream tasks.
- SQLite task event history records dry-run, success, denial, skip and failure outcomes.

## Minimal example
```python
from ishan_mehra.control_plane import ApprovalLedger
from ishan_mehra.task_orchestrator import Task, TaskPlan, TaskOrchestrator

with ApprovalLedger() as approvals:
    with TaskOrchestrator(approvals, database="data/tasks.sqlite3") as engine:
        engine.register("local_calculation", lambda payload: 2 + 2)
        plan = TaskPlan("owner-1", "Calculate a result", (
            Task("calculate", "local_calculation", {"expression": "2+2"}),
        ))
        print(engine.run(plan))  # dry-run only
        print(engine.run(plan, execute=True))
```

## Boundaries / red-team notes
- This is a deterministic execution kernel, not a trained AI model or natural-language planner.
- No browser, shell, arbitrary Python, external API, messaging, payment, or revenue adapter is bundled.
- Registered handlers are trusted code. Only register reviewed handlers; a handler could otherwise perform arbitrary side effects.
- Owner IDs are labels, not authentication. Authenticate the owner outside this module before creating approvals or calling execute.
- The ApprovalLedger must be backed by a durable database in production; default in-memory usage is test/demo only.
- A handler that partially performs an external side effect and then raises may have an ambiguous outcome; use idempotency keys and reconciliation before adding external integrations.
- A task event log is operational history, not tamper-proof audit storage.
- Financial transactions must never be initiated without explicit prior owner approval.

## Verification
Run `python -m pip install -e ".[dev]" && pytest -q`. Gate 3 is PASS only after the CI matrix completes successfully.
