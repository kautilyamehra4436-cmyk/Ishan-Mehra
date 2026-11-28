# Gate 0 Defect Register

## Finding KG-001 — KnowledgeGraph.link error contract
- Reproduced in GitHub Actions on Python 3.11, 3.12 and 3.13.
- Before fix: 10 tests passed and 1 failed on each version.
- Cause: missing node IDs reached SQLite foreign-key enforcement, which raised sqlite3.IntegrityError while the public validation test expected ValueError.
- Proposed fix: validate source and target node existence before insert, retain SQLite foreign-key enforcement as a second integrity layer.
- Regression coverage: added tests for missing source, missing target, and unsupported relation.
- Change isolation: proposed on branch `ultra-max/gate-0-knowledge-fix`; main branch is not modified by this patch.
- Acceptance: fresh GitHub Actions run on the pull request must pass on Python 3.11, 3.12 and 3.13.
- Status: PATCH PROPOSED; NOT YET VERIFIED.
