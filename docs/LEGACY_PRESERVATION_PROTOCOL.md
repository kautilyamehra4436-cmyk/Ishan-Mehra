# Legacy Preservation Protocol v1.0

**Status:** Proposed implementation baseline; draft branch only. No legacy project is deleted, overwritten, merged, or retired by this document.

## 1. Non-destruction invariant

1. Never delete a legacy repository, branch, tag, release, source file, project record, or historical decision as part of modernization.
2. Never overwrite a legacy artifact in place. New work is additive and receives a new path, branch, version, or immutable record.
3. Preserve original names, identifiers, dates, authorship/provenance, and known limitations.
4. If an artifact appears obsolete, mark it `LEGACY / DORMANT / SUPERSEDED`; do not erase it.
5. No cleanup, repository archival, force-push, branch deletion, destructive migration, or replacement of a canonical record without explicit owner approval.

## 2. Preservation layers

- **Git history:** retain original commits and branches; use new feature branches for changes.
- **Release snapshots:** create versioned source snapshots/tags only after verifying the exact commit and contents.
- **Independent backup:** maintain at least one export outside the live GitHub repository when practical. A second copy should be stored separately from the primary working copy.
- **Integrity manifest:** record repository, branch/ref, commit SHA, export date, file list, and SHA-256 checksums.
- **Restore verification:** periodically test that a snapshot can be restored and its checksums match.

A GitHub branch or PR is not, by itself, proof of an independent backup. Backup completion must be recorded only after an export exists and its integrity has been checked.

## 3. Change isolation

- Work on a new, purpose-specific branch.
- Keep pull requests in Draft until reviewed.
- Do not merge to `main` without owner approval.
- Do not modify legacy files when an additive document or adapter can preserve compatibility.
- Record every migration as source -> destination, with a rollback path and a test.
- Prefer adapters and versioned interfaces over forced unification.

## 4. Legacy registry

Every preserved project/artifact must have:
- stable ID and original name;
- repository/location and exact ref or commit when known;
- purpose and capabilities;
- dependencies and interfaces;
- status: ACTIVE, DORMANT, ARCHIVED_COPY, SUPERSEDED, or UNKNOWN;
- preservation location and integrity-check status;
- restore instructions or a clearly marked gap;
- links to related projects and successor modules.

Unknown facts must remain UNKNOWN; never infer that a backup exists.

## 5. Synchronization without erasure

New systems may read legacy knowledge through explicit adapters. They must not silently rewrite legacy data. Shared knowledge uses versioned records, provenance, source IDs, and change events. A correction creates a new version and preserves the previous one.

## 6. Owner approval gates

Explicit owner approval is required before:
- merging a PR into the default branch;
- deleting, renaming, or archiving any legacy asset;
- force-pushing or rewriting history;
- publishing content or connecting external accounts;
- moving private or sensitive data;
- performing financial, security-sensitive, or irreversible actions.

## 7. Required status vocabulary

Use only evidence-backed states:
- PASS — action completed and verified;
- FAIL — attempted and failed;
- BLOCKED — cannot proceed due to a dependency or permission;
- NOT TESTED — no verification performed;
- UNKNOWN — evidence is insufficient.

## 8. First implementation sequence

1. Inventory all known repositories, branches, PRs, modules, and project names.
2. Mark missing information as UNKNOWN.
3. Export a source snapshot and verify its SHA-256 manifest.
4. Test restoration in a separate location.
5. Build read-only adapters for legacy systems.
6. Add synchronization only after the inventory and preservation checks pass.

**Current limitation:** this protocol file does not itself create an external backup. A verified export and restore test must be performed separately.
