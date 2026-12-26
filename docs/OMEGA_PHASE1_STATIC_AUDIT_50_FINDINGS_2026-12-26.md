# OMEGA / Ishan-Mehra — Phase 1 Static Audit (50 Findings)
Date: 2026-12-26
Scope: read-only review of SARVA-SAMMĀN PR #6 branch, its tests, CI workflow, and adjacent safety/core modules.
Base under review: feature/sarva-samman-respect-verification-v0.1 @ 309b4abb8857c3a8fbd4cb451fd6ef9c7a9a5ee1
Audit type: static code + test-coverage review. No local runtime execution or penetration test was performed in this audit.
Preservation: this report is placed on a new branch based on PR #6. No changes to main, existing source files, PR #6, or previous branches.

## Evidence and status rules
- CONFIRMED: directly visible in the reviewed code or workflow.
- COVERAGE GAP: no test/control was found in the reviewed scope; not proof that no external control exists.
- DESIGN LIMITATION: documented limitation or architecture gap, not necessarily a code defect.
- NOT TESTED: requires dynamic, integration, or independent verification.
- Severity: Critical / High / Medium / Low are triage priorities, not exploitability claims.

## A. Input validation and data integrity (F01–F20)

1. **F01 — Non-string viewpoint position raises incidental exception** [Medium, CONFIRMED]. Viewpoint calls .strip() without first validating str; malformed input can raise AttributeError instead of a controlled validation error.
2. **F02 — Non-string viewpoint explanation is not type-checked** [Medium, CONFIRMED]. Length is checked but type is not; values with unexpected types can pass or fail inconsistently.
3. **F03 — Source metadata fields are not type-checked** [Medium, CONFIRMED]. SourceRecord calls .strip() on required fields without explicit type validation.
4. **F04 — Source excerpt type is not validated** [High, CONFIRMED]. A non-string excerpt may pass length validation and later fail in inspect_untrusted_text at regex or UTF-8 encoding.
5. **F05 — Source authenticity status type is not validated** [Low, CONFIRMED]. Membership validation does not provide a deliberate type error contract.
6. **F06 — Claim identifiers and statements lack explicit string type checks** [Medium, CONFIRMED]. .strip() may raise incidental exceptions for malformed values.
7. **F07 — Claim source reference collections are not type-checked** [High, CONFIRMED]. source_ids and counter_source_ids are annotated tuples but runtime callers can supply strings/lists or other objects.
8. **F08 — ResearchPacket question lacks explicit string type validation** [Medium, CONFIRMED]. .strip() can raise AttributeError for malformed input.
9. **F09 — ResearchPacket collection types are not validated** [High, CONFIRMED]. viewpoints, claims, and sources are annotated tuples but are not checked as tuples or as collections of their expected dataclass types.
10. **F10 — Nested packet members are not validated at packet boundary** [High, CONFIRMED]. Invalid nested objects can fail later during review with incidental exceptions.
11. **F11 — Duplicate claim IDs are accepted** [Medium, CONFIRMED]. Only duplicate source IDs are rejected; duplicate claim identifiers can make downstream references ambiguous.
12. **F12 — Duplicate source references within a claim are accepted** [Low, CONFIRMED]. Repeated IDs can produce duplicate source entries in the output.
13. **F13 — Claim reference identifiers are not normalized** [Medium, CONFIRMED]. Whitespace-padded IDs are accepted as distinct references and may fail to match intended sources.
14. **F14 — Source identifiers are not normalized** [Medium, CONFIRMED]. Whitespace-padded identifiers are accepted; uniqueness is only exact-string based.
15. **F15 — No maximum viewpoint count** [High, CONFIRMED]. Individual viewpoint text is bounded but the number of viewpoints is not.
16. **F16 — No maximum references per claim** [High, CONFIRMED]. A claim may carry an unbounded number of supporting/counter references.
17. **F17 — No aggregate packet-size budget** [High, CONFIRMED]. Per-field and some collection caps do not constrain total serialized input size.
18. **F18 — No aggregate output-size budget** [Medium, CONFIRMED]. The output expands viewpoints, claims, references, and safety records without a total output cap.
19. **F19 — Non-string source locator/title/publisher/date values are not explicitly rejected** [Medium, CONFIRMED]. Required fields only receive .strip(); optional fields have no type checks.
20. **F20 — Malformed Unicode edge cases are not tested** [Low, COVERAGE GAP]. Hashing uses UTF-8 encoding; surrogate-containing strings may raise UnicodeEncodeError.

## B. Review logic and evidence semantics (F21–F30)

21. **F21 — Same source can be both support and counter-evidence** [Medium, CONFIRMED]. No rule prevents one source ID appearing in both lists, which can label a claim CONTESTED without independent opposing evidence.
22. **F22 — Claim-level status hides unresolved references when another support exists** [Medium, CONFIRMED]. A claim with one known supporting source and an unknown counter-reference is labelled SOURCE_ATTACHED_NOT_VERIFIED; missing refs are only visible in a separate packet list.
23. **F23 — Counter-only evidence is collapsed into NO_SUPPORTING_SOURCE_ATTACHED** [Low, CONFIRMED]. The output does not explicitly distinguish counter-only from no evidence.
24. **F24 — Packet status precedence can hide simultaneous evidence insufficiency** [Medium, CONFIRMED]. Any contested claim takes packet status precedence over other claims with missing support.
25. **F25 — Respect status can take precedence over security status** [Medium, CONFIRMED]. If both triggers occur, packet status is RESPECT_REVIEW_REQUIRED while security_review_required remains true; consumers must inspect multiple fields.
26. **F26 — Source content safety scan covers excerpt only** [High, CONFIRMED]. Title, locator, publisher, date, and other source metadata are not scanned as untrusted text.
27. **F27 — User question/context/viewpoint/claim text is not passed through injection scan** [High, CONFIRMED]. The security scanner is applied to non-empty source excerpts only.
28. **F28 — Respect scan excludes source excerpts and source metadata** [Medium, CONFIRMED]. Potential personal attacks in quoted source content are not included in the respect-review text.
29. **F29 — Review output omits source locator and title from claim source summaries** [Medium, CONFIRMED]. It returns IDs and authenticity labels but not enough source metadata for a self-contained reviewer handoff.
30. **F30 — Unknown references are not attached to the individual claim review record** [Medium, CONFIRMED]. The packet has a global unknown_source_references list but claim-level status does not enumerate its missing IDs.

## C. Detection and test coverage (F31–F40)

31. **F31 — Injection detector is phrase-list based** [High, DESIGN LIMITATION]. It cannot establish safety of arbitrary retrieved text; this limitation is already acknowledged in documentation.
32. **F32 — Injection detector has no Unicode normalization** [Medium, COVERAGE GAP]. Full-width characters, combining marks, zero-width characters, and homoglyph substitutions are not tested.
33. **F33 — Injection detector has no systematic multilingual coverage** [High, COVERAGE GAP]. Current explicit patterns cover a small English/Hindi phrase set; other languages and paraphrases are not represented.
34. **F34 — No adversarial encoding/obfuscation corpus** [High, COVERAGE GAP]. Base64, HTML entities, escaped text, spacing tricks, and split-token variants are not tested.
35. **F35 — No indirect/persistent injection scenarios** [High, COVERAGE GAP]. Tests do not model multi-document or multi-turn instruction laundering.
36. **F36 — Respect detector has a very small phrase set** [Medium, DESIGN LIMITATION]. The two patterns are a review trigger, not a robust multilingual harassment classifier.
37. **F37 — Respect detector has no quoted-speech/context handling tests** [Medium, COVERAGE GAP]. Benign quotation, academic analysis, satire, and negation can produce false positives or false negatives.
38. **F38 — No property-based or fuzz testing** [Medium, COVERAGE GAP]. The test suite uses fixed examples and parameterized cases, not generated malformed structures.
39. **F39 — No explicit regression test for invalid nested collection members** [High, COVERAGE GAP]. Runtime type-validation weaknesses F07–F10 are not covered.
40. **F40 — No test for duplicate claim IDs or same-ID support/counter conflict** [Medium, COVERAGE GAP]. Evidence integrity edge cases F11 and F21 are untested.

## D. Architecture, security operations, and release controls (F41–F50)

41. **F41 — Source authenticity CHECKED is caller-supplied metadata** [High, DESIGN LIMITATION]. Code does not independently authenticate source identity or provenance; docs correctly disclose this.
42. **F42 — Content hash is not a signature or authenticity proof** [High, DESIGN LIMITATION]. SHA-256 is calculated over excerpt text only; no trusted signer or source identity is bound to it.
43. **F43 — No append-only audit persistence in this module** [High, DESIGN LIMITATION]. Review results are returned in memory; tamper-evident history is not implemented here.
44. **F44 — No authorization or role model in SARVA-SAMMĀN** [High, DESIGN LIMITATION]. The module itself has no owner/role permission checks; integration must enforce them.
45. **F45 — No rate limiting at module boundary** [High, COVERAGE GAP]. Input length caps exist, but request frequency/concurrency controls are outside this module.
46. **F46 — No backup/restore or retention workflow** [Medium, DESIGN LIMITATION]. No persistence lifecycle is implemented or tested by this module.
47. **F47 — No dependency/supply-chain security job in the reviewed CI workflow** [Medium, CONFIRMED]. Workflow installs editable dev dependencies and runs tests but does not show dependency auditing, lockfile verification, or SBOM generation.
48. **F48 — GitHub Actions references are not pinned to immutable commit SHAs** [Medium, CONFIRMED]. Workflow uses version tags actions/checkout@v4 and actions/setup-python@v5 rather than full commit SHA pinning.
49. **F49 — CI tests are not equivalent to independent security testing** [High, DESIGN LIMITATION]. Successful compile, quality, pytest, and CLI steps do not establish penetration-test or production-security status.
50. **F50 — No independent security sign-off or production readiness gate is evidenced** [High, NOT TESTED]. PR documentation explicitly says this is deterministic scaffolding and not production certification.

## Priority queue — first repair batch
P0: F04, F07, F09, F10, F15, F16, F17, F26, F27.
P1: F11, F21, F22, F24, F25, F29, F30, F32–F35, F39, F42, F44, F45.
P2: remaining findings, ordered by impact and reproduction evidence.

## Required next execution
1. Add strict runtime type validation and bounded aggregate packet/reference/viewpoint sizes.
2. Add regression tests reproducing each confirmed input-validation and review-logic defect.
3. Correct claim-level and packet-level status semantics without deleting existing behavior; version any breaking change.
4. Expand injection and respect test corpora with multilingual, obfuscated, quoted, and benign counterexamples.
5. Add integration controls separately: rate limiting, authorization, signed append-only audit, retention, dependency/SBOM checks, and independent review.
6. Run CI on the isolated audit branch and inspect the actual job results.
7. Keep all changes unmerged until explicit owner approval.

## Audit limitations
This is a static audit of the named branch and selected adjacent files. Findings are scoped to reviewed code; some controls may exist in deployment or host layers not included here. No exploit attempt, penetration test, runtime fuzzing, or production deployment inspection was performed.
