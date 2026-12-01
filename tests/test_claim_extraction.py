import pytest

from ishan_mehra.claim_extraction import ClaimExtractionEngine
from ishan_mehra.knowledge import KnowledgeGraph
from ishan_mehra.knowledge_integration import KnowledgeIntegrationEngine


def add_reviewed_doc(engine, title, content, provenance):
    result = engine.ingest_text(title=title, content=content, provenance=provenance)
    doc_id = result["document"]["document_id"]
    engine.mark_reviewed(doc_id, reviewer="test-reviewer")
    return doc_id


def test_extraction_requires_reviewed_document(tmp_path):
    with KnowledgeIntegrationEngine(tmp_path / "gate6.sqlite") as integration:
        with ClaimExtractionEngine(tmp_path / "gate9.sqlite") as extraction:
            doc = integration.ingest_text(
                title="Unreviewed", content="A meaningful statement with several useful terms.",
                provenance="test"
            )["document"]["document_id"]
            with pytest.raises(ValueError, match="REVIEWED"):
                extraction.extract_candidates(integration, doc, domain="science")


def test_extracts_candidates_and_matches_other_reviewed_source(tmp_path):
    with KnowledgeIntegrationEngine(tmp_path / "gate6.sqlite") as integration:
        with ClaimExtractionEngine(tmp_path / "gate9.sqlite") as extraction:
            source_id = add_reviewed_doc(
                integration, "Primary note",
                "Renewable energy storage systems improve grid reliability through advanced battery technology. "
                "The research team measured battery performance across multiple operating conditions.",
                "https://primary.example/report"
            )
            add_reviewed_doc(
                integration, "Independent report",
                "Advanced battery technology can improve grid reliability. Renewable energy storage systems "
                "were evaluated under different operating conditions and performance measures.",
                "https://second.example/report"
            )
            candidates = extraction.extract_candidates(integration, source_id, domain="energy")
            assert candidates
            candidate = candidates[0]
            matches = extraction.match_passages(integration, candidate["candidate_id"], min_score=0.05)
            assert matches
            assert matches[0]["match_method"] == "TOKEN_JACCARD_OVERLAP"
            assert matches[0]["document_title"] == "Independent report"
            assert matches[0]["interpretation"].startswith("Relevance hint only")


def test_acceptance_creates_gate6_pending_claim_not_approved_truth(tmp_path):
    graph = KnowledgeGraph(tmp_path / "graph.sqlite")
    with KnowledgeIntegrationEngine(tmp_path / "gate6.sqlite", graph=graph) as integration:
        with ClaimExtractionEngine(tmp_path / "gate9.sqlite") as extraction:
            doc_id = add_reviewed_doc(
                integration, "Evidence",
                "The local rainfall measurement increased during the seasonal monsoon period.",
                "manual source"
            )
            candidate = extraction.extract_candidates(integration, doc_id, domain="climate")[0]
            accepted = extraction.review_candidate(
                integration, candidate["candidate_id"], decision="accept",
                reviewer="owner", scope="local measurements during the stated period"
            )
            assert accepted["state"] == "ACCEPTED"
            assert accepted["gate6_claim_id"]
            pending = integration.list_claims(doc_id, state="PENDING_REVIEW")
            assert len(pending) == 1
            assert pending[0]["claim_id"] == accepted["gate6_claim_id"]
            assert graph.get_node(accepted["gate6_claim_id"]) is None
            integration.approve_document(doc_id, reviewer="owner")
            approved = integration.approve_claim(accepted["gate6_claim_id"], reviewer="owner")
            assert approved["state"] == "APPROVED"
            assert graph.get_node(accepted["gate6_claim_id"])["kind"] == "claim"
    graph.close()


def test_reject_candidate_never_creates_gate6_claim(tmp_path):
    with KnowledgeIntegrationEngine(tmp_path / "gate6.sqlite") as integration:
        with ClaimExtractionEngine(tmp_path / "gate9.sqlite") as extraction:
            doc_id = add_reviewed_doc(
                integration, "Research", "The river water quality changed after rainfall events.",
                "manual"
            )
            candidate = extraction.extract_candidates(integration, doc_id, domain="environment")[0]
            rejected = extraction.review_candidate(
                integration, candidate["candidate_id"], decision="reject",
                reviewer="owner", scope="not relevant"
            )
            assert rejected["state"] == "REJECTED"
            assert integration.list_claims(doc_id) == []


def test_matcher_excludes_unreviewed_documents_and_self_source(tmp_path):
    with KnowledgeIntegrationEngine(tmp_path / "gate6.sqlite") as integration:
        with ClaimExtractionEngine(tmp_path / "gate9.sqlite") as extraction:
            doc_id = add_reviewed_doc(
                integration, "Reviewed",
                "Scientific observations describe water quality and river pollution measurements.",
                "source one"
            )
            integration.ingest_text(
                title="Not reviewed",
                content="Water quality river pollution measurements scientific observations.",
                provenance="source two"
            )
            candidate = extraction.extract_candidates(integration, doc_id, domain="water")[0]
            matches = extraction.match_passages(integration, candidate["candidate_id"], min_score=0.0)
            assert all(item["document_id"] != doc_id for item in matches)
            assert all(item["document_title"] != "Not reviewed" for item in matches)


def test_input_bounds_and_unknown_candidate(tmp_path):
    with ClaimExtractionEngine(tmp_path / "gate9.sqlite") as extraction:
        with pytest.raises(ValueError):
            extraction.list_candidates(limit=0)
        with pytest.raises(KeyError):
            extraction.get_candidate("missing")
        with pytest.raises(ValueError):
            extraction.match_passages(extraction, "missing")
