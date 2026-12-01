import pytest

from ishan_mehra.knowledge import KnowledgeGraph
from ishan_mehra.knowledge_integration import KnowledgeIntegrationEngine


def test_ingest_chunks_and_preserves_provenance(tmp_path):
    with KnowledgeIntegrationEngine(tmp_path / "integration.sqlite", chunk_size=100, overlap=10) as engine:
        content = "A" * 250
        result = engine.ingest_text(title="Research note", content=content, provenance="user supplied")
        assert result["duplicate"] is False
        assert result["chunk_count"] == 3
        chunks = engine.get_chunks(result["document"]["document_id"])
        assert chunks[0]["start_offset"] == 0
        assert chunks[-1]["end_offset"] == len(content)
        assert result["document"]["state"] == "INGESTED"
        assert result["document"]["provenance"] == "user supplied"


def test_duplicate_content_is_deduplicated_by_hash(tmp_path):
    with KnowledgeIntegrationEngine(tmp_path / "integration.sqlite") as engine:
        first = engine.ingest_text(title="One", content="same content", provenance="source A")
        second = engine.ingest_text(title="Two", content="same content", provenance="source B")
        assert second["duplicate"] is True
        assert second["document"]["document_id"] == first["document"]["document_id"]
        assert engine.list_documents().__len__() == 1


def test_no_graph_write_before_explicit_approval(tmp_path):
    graph = KnowledgeGraph(tmp_path / "graph.sqlite")
    with KnowledgeIntegrationEngine(tmp_path / "integration.sqlite", graph=graph) as engine:
        doc = engine.ingest_text(title="Note", content="A test note", provenance="manual")
        document_id = doc["document"]["document_id"]
        assert graph.get_node(document_id) is None
        with pytest.raises(ValueError):
            engine.approve_document(document_id, reviewer="owner")
        engine.mark_reviewed(document_id, reviewer="owner")
        engine.approve_document(document_id, reviewer="owner")
        assert graph.get_node(document_id)["kind"] == "source"
    graph.close()


def test_claim_requires_reviewed_and_approved_source(tmp_path):
    graph = KnowledgeGraph(tmp_path / "graph.sqlite")
    with KnowledgeIntegrationEngine(tmp_path / "integration.sqlite", graph=graph) as engine:
        doc = engine.ingest_text(title="Note", content="Claim source text", provenance="manual")
        document_id = doc["document"]["document_id"]
        with pytest.raises(ValueError):
            engine.add_candidate_claim(document_id, statement="Claim", scope="Scope", domain="test")
        engine.mark_reviewed(document_id, reviewer="owner")
        claim_id = engine.add_candidate_claim(document_id, statement="Claim", scope="Scope", domain="test")
        with pytest.raises(ValueError):
            engine.approve_claim(claim_id, reviewer="owner")
        engine.approve_document(document_id, reviewer="owner")
        approved = engine.approve_claim(claim_id, reviewer="owner")
        assert approved["state"] == "APPROVED"
        assert graph.get_node(claim_id)["kind"] == "claim"
        assert graph.neighborhood(document_id)[0]["relation"] == "derived_from"
    graph.close()


def test_rejected_claim_never_enters_graph(tmp_path):
    graph = KnowledgeGraph(tmp_path / "graph.sqlite")
    with KnowledgeIntegrationEngine(tmp_path / "integration.sqlite", graph=graph) as engine:
        doc = engine.ingest_text(title="Note", content="Text", provenance="manual")
        document_id = doc["document"]["document_id"]
        engine.mark_reviewed(document_id, reviewer="owner")
        claim_id = engine.add_candidate_claim(document_id, statement="No", scope="Scope", domain="test")
        engine.reject_claim(claim_id, reviewer="owner")
        engine.approve_document(document_id, reviewer="owner")
        assert graph.get_node(claim_id) is None
    graph.close()


def test_input_validation_and_archiving(tmp_path):
    with KnowledgeIntegrationEngine(tmp_path / "integration.sqlite") as engine:
        with pytest.raises(ValueError):
            engine.ingest_text(title="", content="valid", provenance="manual")
        doc = engine.ingest_text(title="Note", content="valid", provenance="manual")
        document_id = doc["document"]["document_id"]
        archived = engine.archive_document(document_id, reviewer="owner")
        assert archived["state"] == "ARCHIVED"
        with pytest.raises(ValueError):
            engine.mark_reviewed(document_id, reviewer="owner")
