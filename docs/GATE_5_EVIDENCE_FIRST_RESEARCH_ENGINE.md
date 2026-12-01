# Gate 5 — Evidence-First Research & Verification Engine

## Purpose
Create a persistent, inspectable research ledger that separates claims from sources, records evidence for and against a claim, preserves provenance, and produces a cautious evidence assessment. It is designed to complement the existing KnowledgeGraph and PersistentMemory modules; it does not replace them.

## New files
- `src/ishan_mehra/research_engine.py`
- `tests/test_research_engine.py`
- `docs/GATE_5_EVIDENCE_FIRST_RESEARCH_ENGINE.md`

## Data model
- **Source:** title, type, author/publisher, publication date, access timestamp, locator/URL, excerpt, manually rated quality (1–5), reason for rating, and independence group.
- **Claim:** a precise statement, scope, and research domain.
- **Evidence link:** supports, contradicts, or contextualizes, with a written rationale.
- **Assessment:** supporting and contradicting weights, independent-group counts, evidence balance, status, and all linked source metadata.

## Assessment rules
1. No evidence -> `INSUFFICIENT_EVIDENCE`.
2. Only recorded support -> `SUPPORTED_BY_RECORDED_EVIDENCE`.
3. Only recorded contradiction -> `CONTRADICTED_BY_RECORDED_EVIDENCE`.
4. Both directions -> `MIXED_EVIDENCE`.
5. Context-only sources do not count as support or contradiction.
6. Within each direction, sources sharing a declared independence group contribute only the highest quality rating. This reduces duplicate/syndicated-source inflation.
7. Evidence balance is `(support_weight - contradiction_weight) / (support_weight + contradiction_weight)`, from -1 to +1. It is a heuristic index, **not** a probability, confidence interval, proof, or truth score.

## Zero-budget operation
Uses Python standard library SQLite and JSON only. No paid API, model call, network connection, or external package was added. The engine can run locally on a phone-compatible Python environment or computer where Python is available; a mobile UI is not included.

## Security and research integrity
- Sources and ratings are user-supplied records; the system does not authenticate URLs, authors, publishers, publication dates, quotations, or source independence.
- A source's presence in the database does not establish that it supports the claim.
- Rationale is required for every evidence link so later reviewers can inspect why it was classified.
- Claims and source text are untrusted data, never executable instructions.
- Do not store passwords, API keys, private tokens, or unnecessary sensitive personal data in research records.
- The engine does not browse, scrape, or automatically verify external material. Use the separate model/tool and approval layers for any future connected research adapter.

## Known limitations
- No automated fact-checking, source reputation database, citation parser, web search, PDF ingestion, OCR, semantic search, or LLM synthesis.
- Manual source-quality ratings and independence groups can be wrong or biased.
- The arithmetic summary does not account for study design, sample size, effect size, preregistration, methodological flaws, or domain-specific evidence hierarchies.
- The assessment is descriptive and should not be treated as a scientific consensus determination.
- No user authentication, encryption at rest, cloud sync, multi-device sync, backup scheduler, or mobile dashboard.
- No financial action or revenue generation is implemented.

## Acceptance criteria
1. Test suite passes on Python 3.11, 3.12, and 3.13.
2. Claims can be created and searched.
3. Sources preserve provenance and manual quality-rating rationale.
4. Supporting, contradicting, and contextual evidence are distinguished.
5. Duplicate sources in the same declared independence group are not double-counted within a direction.
6. Claims with mixed evidence remain visibly mixed.
7. Empty evidence remains insufficient, never silently upgraded to true.
8. No external dependency, paid API, or secret is introduced.
