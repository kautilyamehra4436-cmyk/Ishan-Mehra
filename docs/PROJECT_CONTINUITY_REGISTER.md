# Project Continuity & Legacy Register

**Register version:** 1.0  
**Review date:** 2026-12-13  
**Repository:** `kautilyamehra4436-cmyk/Ishan-Mehra`  
**Purpose:** Preserve prior work and prevent modernization from erasing project history.

## Preservation rule

This register is additive. It does not replace prior specifications, repositories, branches, or project identities. Unknown details remain explicitly unknown until inspected.

## Known repository and pull-request records

| Record | Known facts | Current evidence-backed status |
|---|---|---|
| Ishan-Mehra repository | Public GitHub repository; default branch `main`; main commit observed during this work: `db3564df67ae47d1bc5275d2572b93e058c22781` | Repository exists; this commit is the observed main ref at audit time |
| Gate 11 / PR #3 | Branch previously recorded as `fix/gate11-privacy-and-quality-regressions-2026-12-13` | Draft status was reported in prior project record; current live state not rechecked in this register |
| Gate 12 / PR #4 | `feature/shared-research-to-youtube-vishnu-pipeline`; adds a shared research-to-YouTube and VISHNU ANANTA draft pipeline | Live GitHub API check on 2026-12-13: PR open, not merged, draft; base `main`; head is the feature branch |
| Gate 12 CI | Prior recorded run reported 108/108 tests and 3/3 Python matrix jobs passing | Test result applies to that CI run and fake gateway tests; not proof of live model inference, Android deployment, video rendering, or publishing |

## Project identities to preserve

The following names and roles are carried forward from the owner's prior project specifications. They are not asserted to be separate repositories unless a repository is verified.

| Project identity | Preserved purpose / role | Repository mapping |
|---|---|---|
| Ishan-Mehra | Research, knowledge, memory, evidence, LLM integration | Known repository above |
| ANANTA | Governance, safety, policy and approval framework | UNKNOWN |
| my-brain / Advait | Planning, task coordination and controlled execution | UNKNOWN |
| OMEGA | Private AI, diagnostics, security and longer-term hybrid system | UNKNOWN |
| VAK MAHA-ENGINE | Proposed Sanskrit-Hindi language and meaning capability | Design proposal; implementation not verified |
| YouTube | Public educational and devotional communication channel | Channel/account mapping UNKNOWN |
| VISHNU ANANTA | Knowledge, devotional storytelling, characters, scenes and experience | Software/repository mapping UNKNOWN |

## Required audit fields still open

- [ ] Enumerate every repository the owner considers part of the legacy ecosystem.
- [ ] Inspect all branches and tags, including dormant branches.
- [ ] Inspect PR #3 live status and preserve its exact head/base refs.
- [ ] Record Gate 12 PR #4 head commit and CI run identifiers.
- [ ] Map ANANTA, Advait, OMEGA and VISHNU ANANTA to their actual repositories or mark them as design-only.
- [ ] Export an independent repository snapshot.
- [ ] Generate SHA-256 checksums for the export.
- [ ] Restore the export into a separate location and verify checksums.
- [ ] Record the backup location without exposing credentials or private secrets.

## Status discipline

- **VERIFIED:** directly checked against the repository or a test result.
- **OWNER-RECORDED:** supplied in prior owner specifications but not independently rechecked.
- **UNKNOWN:** not yet established.
- **NOT TESTED:** no execution or restore test has occurred.

## Non-destructive next step

Complete the inventory before building synchronization adapters. The first synchronization release must be read-only against legacy sources. Any future write-back must create a new version and preserve the prior record.
