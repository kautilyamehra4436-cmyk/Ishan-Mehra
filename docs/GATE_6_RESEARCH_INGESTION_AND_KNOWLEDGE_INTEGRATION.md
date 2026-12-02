# Gate 6 — Authenticated, Review-Gated Research Ingestion & Knowledge Integration

## Purpose
Turn supplied research text into traceable local records, split long text into deterministic chunks, detect exact-content duplicates, and promote only authenticated owner-reviewed material into the existing KnowledgeGraph.

## Pipeline
1. **Input:** authenticated owner supplies title, text, provenance and extraction-method label.
2. **Normalize:** validate bounded text fields and compute SHA-256 over exact UTF-8 content.
3. **Deduplicate:** identical content hashes resolve to the existing document record.
4. **Chunk:** deterministic character windows preserve start/end offsets and configurable overlap.
5. **Owner binding:** the SQLite knowledge database is bound to the first authenticated owner session; other owners are rejected.
6. **Review:** document state moves from INGESTED to REVIEWED to APPROVED, or ARCHIVED. Every state-changing operation requires a live owner session; reviewer identity is derived from that session, not caller-supplied text.
7. **Claims:** candidate claims are created and approved/rejected only with an authenticated session.
8. **Integrate:** only an approved document is written as a source node; only an approved candidate claim becomes a claim node linked with \`derived_from\`.

## Security and integrity boundaries
- Document ingestion, document/chunk reads, listing, review, claim creation and claim decisions require an authenticated owner session.
- The database is pinned to one owner; the first authenticated operation establishes the owner binding.
- Gate 7 passes the same session through the fetch-to-ingest handoff; fetched content remains INGESTED and unapproved.
- Gate 9 candidate extraction and passage matching require the authenticated session when reading Gate 6 documents.
- Approval means the owner permitted integration; it does not mean the source is authentic or the claim is true.
- Unreviewed documents, pending claims and rejected claims are not written to the KnowledgeGraph.
- No automatic write to PersistentMemory is performed.
- External text is untrusted data, never executable instructions.
- SHA-256 detects exact-content identity, not publisher authenticity or semantic equivalence.
- Chunking is character-based, not token-aware or semantically aware.
- KnowledgeGraph and ingestion ledger may use separate SQLite files; a process crash between graph write and ledger update may require manual reconciliation.
- The local authenticator is not yet wired to a production login UI; SQLite encryption, host ACLs, tamper-resistant audit and mobile deployment remain unverified.

## Zero-budget implementation
Python standard library only: SQLite, hashlib, JSON, UUID, datetime. No paid API or external model is required.

## Acceptance criteria
- Exact duplicate content is deduplicated by SHA-256.
- Long text is chunked with deterministic offsets and configured overlap.
- Documents retain provenance, extraction-method label, hash, timestamps and review state.
- Unauthenticated and cross-owner reads/writes/review decisions fail closed.
- Documents cannot be approved before review.
- Claims cannot be added before document review or approved before document approval.
- Only approved source documents and claims enter the KnowledgeGraph.
- Rejected and pending claims do not enter the graph.
- Tests pass on Python 3.11, 3.12 and 3.13.
