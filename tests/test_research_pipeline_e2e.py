from email.message import Message

from ishan_mehra.claim_extraction import ClaimExtractionEngine
from ishan_mehra.knowledge import KnowledgeGraph
from ishan_mehra.knowledge_integration import KnowledgeIntegrationEngine
from ishan_mehra.multi_source_verification import MultiSourceVerificationEngine
from ishan_mehra.public_source_acquirer import PublicSourceAcquirer
from ishan_mehra.owner_auth import OwnerAuthenticator


class OfflineAcquirer(PublicSourceAcquirer):
    """Deterministic transport fixture: exercises Gate 7 parsing and Gate 6 handoff."""
    def __init__(self, text):
        super().__init__(allowed_hosts={"research.example"})
        self.body = text.encode("utf-8")

    def _resolve_public(self, host, port):
        assert host == "research.example"
        assert port == 443

    def _request_once(self, url):
        headers = Message()
        headers["Content-Type"] = "text/plain; charset=utf-8"
        return 200, headers, self.body


def test_gate7_to_gate9_research_pipeline_end_to_end(tmp_path):
    fetched_text = (
        "Renewable energy storage systems improve grid reliability through advanced battery technology. "
        "Researchers measured battery performance under several operating conditions."
    )
    comparison_text = (
        "Advanced battery technology can improve grid reliability. Renewable energy storage systems "
        "were evaluated under different operating conditions and performance measures."
    )
    auth = OwnerAuthenticator(tmp_path / "owner-auth.sqlite", iterations=100_000)
    auth.register_owner("owner", "correct-horse-battery")
    session = auth.authenticate("owner", "correct-horse-battery")
    assert session is not None
    graph = KnowledgeGraph(tmp_path / "graph.sqlite")
    with KnowledgeIntegrationEngine(tmp_path / "gate6.sqlite", graph=graph, authenticator=auth) as gate6:
        with ClaimExtractionEngine(tmp_path / "gate9.sqlite", authenticator=auth) as gate9:
            with MultiSourceVerificationEngine(tmp_path / "gate8.sqlite", authenticator=auth) as gate8:
                # Gate 7 -> Gate 6: fetched content is stored as INGESTED, never auto-approved.
                acquired = OfflineAcquirer(fetched_text).fetch_into_gate6(
                    "https://research.example/primary", gate6,
                    session_token=session.token,
                )
                primary_doc_id = acquired["ingestion"]["document"]["document_id"]
                assert acquired["fetch"]["verification_status"] == "UNVERIFIED_SOURCE_CONTENT"
                assert gate6.get_document(primary_doc_id, session_token=session.token)["state"] == "INGESTED"

                # A second source is also ingested and explicitly reviewed.
                comparison = gate6.ingest_text(
                    title="Comparison source", content=comparison_text,
                    provenance="https://comparison.example/report",
                    session_token=session.token,
                )
                comparison_doc_id = comparison["document"]["document_id"]
                gate6.mark_reviewed(primary_doc_id, session_token=session.token)
                gate6.mark_reviewed(comparison_doc_id, session_token=session.token)

                # Gate 9 extracts sentence candidates and suggests lexical matches only.
                candidates = gate9.extract_candidates(
                    gate6, primary_doc_id, domain="energy", session_token=session.token, max_candidates=10
                )
                assert candidates
                candidate = candidates[0]
                matches = gate9.match_passages(
                    gate6, candidate["candidate_id"], session_token=session.token, top_k=5, min_score=0.05
                )
                assert matches
                assert matches[0]["document_id"] == comparison_doc_id
                assert "Relevance hint only" in matches[0]["interpretation"]

                # Candidate acceptance still creates a Gate 6 PENDING_REVIEW claim.
                reviewed = gate9.review_candidate(
                    gate6, candidate["candidate_id"], decision="accept",
                    session_token=session.token,
                    scope="The source's stated research context and measured conditions"
                )
                assert reviewed["state"] == "ACCEPTED"
                claim_id = reviewed["gate6_claim_id"]
                assert gate6.list_claims(primary_doc_id, session_token=session.token, state="PENDING_REVIEW")[0]["claim_id"] == claim_id
                assert graph.get_node(claim_id) is None

                # Gate 6's separate approval is required before graph integration.
                gate6.approve_document(primary_doc_id, session_token=session.token)
                approved = gate6.approve_claim(claim_id, session_token=session.token)
                assert approved["state"] == "APPROVED"
                assert graph.get_node(claim_id)["kind"] == "claim"

                # Gate 8 stores human-entered evidence directions; Gate 9 never inferred them.
                cross_claim = gate8.add_claim(
                    session_token=session.token,
                    statement=candidate["statement"],
                    scope="The reviewed source scope above",
                    domain="energy"
                )
                source_a = gate8.add_source(
                    session_token=session.token,
                    source_id="gate7-primary", title="Fetched primary text",
                    source_type="other", quality_rating=3,
                    quality_reason="Test fixture; quality not independently assessed",
                    independence_group="primary-origin",
                    locator="https://research.example/primary",
                    excerpt=fetched_text,
                    content_hash=acquired["fetch"]["content_hash"],
                )
                source_b = gate8.add_source(
                    session_token=session.token,
                    source_id="gate7-comparison", title="Comparison text",
                    source_type="other", quality_rating=3,
                    quality_reason="Test fixture; quality not independently assessed",
                    independence_group="comparison-origin",
                    locator="https://comparison.example/report",
                    excerpt=comparison_text,
                )
                gate8.link_evidence(
                    session_token=session.token,
                    claim_id=cross_claim, source_id=source_a,
                    relation="supports",
                    rationale="Human test reviewer inspected the primary passage."
                )
                gate8.link_evidence(
                    session_token=session.token,
                    claim_id=cross_claim, source_id=source_b,
                    relation="contextualizes",
                    rationale="Human test reviewer judged this passage contextually relevant."
                )
                report = gate8.verify_claim(cross_claim, session_token=session.token)
                assert report["status"] == "SUPPORTED_BY_RECORDED_EVIDENCE"
                assert report["cross_source_summary"]["distinct_source_records"] == 2
                assert report["contextual_sources"] == 1

    graph.close()
    auth.close()
