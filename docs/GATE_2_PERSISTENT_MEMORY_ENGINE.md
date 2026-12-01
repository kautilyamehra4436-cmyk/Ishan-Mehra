# Gate 2 — Persistent Intelligence & Memory Engine

## Implemented in this increment
- New additive module: `src/ishan_mehra/persistent_memory.py`; the original `memory.py` remains unchanged.
- SQLite persistence across process restarts when the same database path is reused.
- Owner and namespace isolation on every read/search/list operation.
- Structured records: category, key, JSON value, source/provenance, confidence, sensitivity, timestamps, optional expiry, version and status.
- Corrections increment versions and retain the previous snapshot in a revision table.
- Search, listing, expiry filtering, soft status changes, JSON backup and schema/owner/namespace-validated restore.
- Rejects unsupported sensitivity labels; do not put passwords, API keys, payment credentials, government IDs or other secrets in this database.

## Usage
```python
from ishan_mehra.persistent_memory import PersistentMemory

with PersistentMemory("data/ishan_memory.sqlite3") as memory:
    memory.put(
        owner_id="owner-1",
        namespace="personal",
        category="goal",
        key="first_revenue_pilot",
        value={"status": "research"},
        source="explicit user instruction",
        confidence=1.0,
        sensitivity="personal",
    )
    print(memory.search("owner-1", "personal", "revenue"))
```

Export with `memory.export_json(owner_id, namespace)`. Restore only into a trusted local database using `restore_json(..., expected_owner_id=..., expected_namespace=...)`.

## Security and limitations
- This is a local storage library, not a hosted or cross-device sync service.
- SQLite file encryption, OS-level access control, authenticated owner identity, UI, automatic backups and restore drills are not implemented.
- Owner IDs are isolation labels, not authentication. A caller must authenticate the owner before using this API.
- Never store credentials or secrets. Backups contain the stored data in readable JSON; protect the file and backup location.
- Search uses SQLite text matching, not semantic/vector retrieval.
- Memory records are data, not trusted instructions. The future orchestrator must treat retrieved content as untrusted context and apply policy checks before acting.

## Gate 2 verification
Run `python -m pip install -e ".[dev]" && pytest -q`. Gate status is PASS only when the repository CI run completes successfully across the configured Python versions. No claim of cloud persistence or autonomous memory is made.
