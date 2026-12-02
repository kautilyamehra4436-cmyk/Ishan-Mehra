# Gate 2 — Authenticated Persistent Intelligence & Memory Engine

## Implemented in this increment
- SQLite persistence across process restarts when the same database path is reused.
- Every public read/write operation requires a live OwnerAuthenticator session whose owner ID matches the requested owner scope.
- Structured records: category, key, JSON value, source/provenance, confidence, sensitivity, timestamps, optional expiry, version and status.
- Corrections increment versions and retain the previous snapshot in a revision table.
- Search, listing, expiry filtering, soft status changes, JSON backup and schema/owner/namespace-validated restore.
- Rejects unsupported sensitivity labels; do not put passwords, API keys, payment credentials, government IDs or other secrets in this database.

## Usage
Create or authenticate the owner using \`OwnerAuthenticator\`, then pass the session token to every memory operation:

\`\`\`python
from ishan_mehra.owner_auth import OwnerAuthenticator
from ishan_mehra.persistent_memory import PersistentMemory

auth = OwnerAuthenticator("data/owner-auth.sqlite3")
# First-time setup is performed locally and interactively by the host application:
# auth.register_owner("owner-1", password_from_secure_local_prompt)
session = auth.authenticate("owner-1", password_from_secure_local_prompt)
if session is None:
    raise PermissionError("owner authentication failed")

with PersistentMemory("data/ishan_memory.sqlite3", authenticator=auth) as memory:
    memory.put(
        owner_id="owner-1",
        namespace="personal",
        category="goal",
        key="first_revenue_pilot",
        value={"status": "research"},
        source="explicit user instruction",
        confidence=1.0,
        sensitivity="personal",
        session_token=session.token,
    )
    print(memory.search("owner-1", "personal", "revenue", session_token=session.token))
auth.close()
\`\`\`

## Security and limitations
- This is local storage, not hosted or cross-device sync.
- SQLite file encryption, OS-level file ACL configuration, UI, automatic backups and restore drills are not implemented.
- The owner ID is not accepted as proof by itself; the session must be live and belong to the same owner.
- Backups contain readable JSON; protect backup files and locations.
- Search uses SQLite text matching, not semantic/vector retrieval.
- The original \`memory.py\` remains as a separate legacy/simple store and is not covered by this authenticated interface. Do not use it for sensitive production memory until it is retired or separately secured.
- Memory records are data, not trusted instructions. Retrieved content must not override system policy or approval requirements.

## Gate 2 verification
The latest full CI evidence must be checked on the current PR head. Gate 2 is not a production-security PASS until OS-level storage protection, backup/restore drills and real application integration are verified.
