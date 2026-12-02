# Gate 8 — Authenticated Multi-Source Research & Cross-Verification Engine

## Purpose
Build on Gate 5's evidence ledger to organize source lineage, declared independence groups, supporting/contradicting evidence and cross-source summaries.

## Implemented
- MultiSourceVerificationEngine requires OwnerAuthenticator and a live session for source registration, claim creation, evidence linking, verification and report export.
- Both the cross-source metadata database and the underlying ResearchEngine database bind to the first authenticated owner.
- Forged sessions and cross-owner access are denied.
- Each source records title/type, publisher/author, publication date, locator, manual quality rating/reason, optional content hash, lineage note and required declared independence group.
- HTTP(S) locator parsing extracts only a normalized hostname; this does not prove publisher identity or independence.
- Same declared independence group is counted once per evidence direction.
- Reports include source count, distinct hostnames, declared groups, lineage metadata, evidence status and interpretation caveats.

## Security and truth boundaries
- Claim, relation, rationale, quality rating and independence group are manually supplied.
- No automatic claim extraction, semantic entailment, source authentication, publisher ownership resolution, plagiarism detection or truth verification.
- Different hostnames do not prove independent sources. Syndication, common ownership, funding, copied content and derivative reporting require human review.
- Evidence balance is heuristic, not probability or proof.
- SQLite is not encrypted at rest. There is no production login UI, cloud sync or tamper-proof audit.
- Gate 7 fetched material remains INGESTED in Gate 6 until a separate owner review/approval.
- Gate 5 and Gate 8 can use separate SQLite stores; no distributed transaction or crash-recovery protocol is implemented.

## Usage
~~~python
from ishan_mehra.owner_auth import OwnerAuthenticator
from ishan_mehra.multi_source_verification import MultiSourceVerificationEngine

auth = OwnerAuthenticator("data/owner-auth.sqlite3")
session = auth.authenticate("owner-1", password_from_secure_local_prompt)
if session is None:
    raise PermissionError("owner authentication failed")

with MultiSourceVerificationEngine("data/cross.sqlite", authenticator=auth) as research:
    claim = research.add_claim(
        session_token=session.token,
        statement="Exact claim to evaluate",
        scope="Time, place or population covered",
        domain="history",
    )
    source = research.add_source(
        session_token=session.token,
        title="Source title",
        source_type="primary",
        quality_rating=4,
        quality_reason="Human review of primary-source context",
        independence_group="publisher-or-origin-identifier",
        locator="https://example.org/document",
    )
    research.link_evidence(
        session_token=session.token,
        claim_id=claim,
        source_id=source,
        relation="supports",
        rationale="Explain precisely what this passage supports",
    )
    print(research.export_report(claim, session_token=session.token))
auth.close()
~~~

## Gate 8 PASS criteria
- Multiple supporting and contradicting sources are reported together.
- Same declared origin is not double-counted.
- Hostname and declared independence group remain distinct.
- Unregistered sources cannot be linked.
- Claims with no evidence remain INSUFFICIENT_EVIDENCE.
- Forged and cross-owner sessions are rejected.
- Python 3.11, 3.12 and 3.13 CI, compileall, pytest and CLI self-check pass.
