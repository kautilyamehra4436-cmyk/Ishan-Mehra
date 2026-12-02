# Gate 5 — Authenticated Evidence-First Research & Verification Engine

## Purpose
Create a persistent, inspectable research ledger that separates claims from sources, records evidence for and against a claim, preserves provenance, and produces a cautious evidence assessment.

## Data model
- Source: title, type, author/publisher, publication date, access timestamp, locator/URL, excerpt, manually rated quality (1–5), reason for rating, and independence group.
- Claim: precise statement, scope, and research domain.
- Evidence link: supports, contradicts, or contextualizes, with a written rationale.
- Assessment: supporting and contradicting weights, independent-group counts, evidence balance, status, and linked source metadata.

## Assessment rules
1. No evidence -> INSUFFICIENT_EVIDENCE.
2. Only recorded support -> SUPPORTED_BY_RECORDED_EVIDENCE.
3. Only recorded contradiction -> CONTRADICTED_BY_RECORDED_EVIDENCE.
4. Both directions -> MIXED_EVIDENCE.
5. Context-only sources do not count as support or contradiction.
6. Within each direction, sources sharing a declared independence group contribute only the highest quality rating.
7. Evidence balance is a heuristic index, not probability, proof, or truth score.

## Security
- ResearchEngine requires OwnerAuthenticator and a live session for source/claim writes, evidence linking, claim evaluation, search and export.
- Each research database is bound to its first authenticated owner; forged sessions and cross-owner access are denied.
- Source ratings, rationales and independence groups remain human-supplied metadata, not verified facts.
- Claim and source text are untrusted data, never executable instructions.
- SQLite is not encrypted at rest; host ACLs, backups and production UI remain external requirements.

## Limitations
- No automated fact-checking, source reputation database, citation parser, web search, PDF ingestion, OCR, semantic search or LLM synthesis.
- Manual source-quality ratings and independence groups can be wrong or biased.
- Arithmetic summaries do not account for study design, sample size, effect size or domain-specific evidence hierarchies.
- No cloud sync, multi-device sync, backup scheduler or mobile dashboard.

## Acceptance criteria
- Authenticated owner access and cross-owner isolation.
- Provenance and manual quality-rating rationale preserved.
- Supporting, contradicting and contextual evidence distinguished.
- Duplicate sources in the same declared independence group not double-counted within a direction.
- Mixed evidence remains visibly mixed; empty evidence remains insufficient.
- Python 3.11, 3.12 and 3.13 CI pass.
