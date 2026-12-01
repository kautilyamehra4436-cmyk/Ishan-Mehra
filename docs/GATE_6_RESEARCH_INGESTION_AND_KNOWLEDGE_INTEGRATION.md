# Gate 6 — Review-Gated Research Ingestion & Knowledge Integration

## Purpose
Turn supplied research text into traceable local records, split long text into deterministic chunks, detect exact-content duplicates, and promote only human-reviewed material into the existing KnowledgeGraph.

## Added files
- `src/ishan_mehra/knowledge_integration.py`
- `tests/test_knowledge_integration.py`
- `docs/GATE_6_RESEARCH_INGESTION_AND_KNOWLEDGE_INTEGRATION.md`

## Pipeline
1. **Input:** caller supplies a title, text, provenance description, and extraction-method label. The module does not crawl directories or fetch URLs.
2. **Normalize:** validate bounded text fields and compute SHA-256 over exact UTF-8 content.
3. **Deduplicate:** identical content hashes resolve to the existing document record; no duplicate record is created.
4. **Chunk:** deterministic character windows preserve start/end offsets and configurable overlap.
5. **Review:** document state moves from INGESTED to REVIEWED to APPROVED, or ARCHIVED. Approval requires a named reviewer.
6. **Claims:** a human enters candidate claims against a reviewed document. Each claim remains PENDING_REVIEW until explicitly approved or rejected.
7. **Integrate:** only an approved document is written as a source node; only an approved candidate claim becomes a claim node linked with `derived_from`. Provenance includes the source document ID and content hash.

## Safety and integrity boundaries
- Ingestion is local and offline. No web search, URL fetching, browser automation, PDF parsing, OCR, or external connector is implemented.
- The module does not automatically extract claims or infer facts. Candidate claims are human-entered.
- Approval means a reviewer permitted integration; it does not mean the source is authentic or the claim is true.
- Unreviewed documents, pending claims, and rejected claims are not written to the KnowledgeGraph.
- No automatic write to PersistentMemory is performed. Memory promotion remains a separate, deliberate operation.
- Text is stored as data, never executed as code or instructions.
- SHA-256 detects exact-content identity, not source authenticity or semantic equivalence.
- Chunking is character-based, not token-aware or semantically aware.
- The caller is responsible for providing lawful material and accurate provenance.
- A reviewer name is an audit label, not authenticated identity. Production deployment still needs owner authentication, encrypted storage, backups, and tamper-resistant audit.
- The graph write and ingestion-ledger update use separate SQLite databases when separately configured; a process crash between them can require manual reconciliation. Use a shared database path only after schema compatibility is assessed.

## Zero-budget implementation
Python standard library only: SQLite, hashlib, JSON, UUID, datetime. No paid API, extra package, secret, or network connection.

## Acceptance criteria
- Exact duplicate text is deduplicated by SHA-256.
- Long text is chunked with deterministic offsets and configured overlap.
- Every document retains provenance, extraction-method label, hash, timestamps, and review state.
- Documents cannot be approved before review.
- Claims cannot be added before document review or approved before document approval.
- Only approved source documents and approved claims enter the KnowledgeGraph.
- Rejected and pending claims do not enter the graph.
- Existing files and Gate 1–5 modules remain unchanged.
- Tests pass on Python 3.11, 3.12, and 3.13.
