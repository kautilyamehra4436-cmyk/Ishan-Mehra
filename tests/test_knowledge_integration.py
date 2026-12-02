import pytest

from ishan_mehra.knowledge import KnowledgeGraph
from ishan_mehra.knowledge_integration import KnowledgeIntegrationEngine
from ishan_mehra.owner_auth import OwnerAuthenticator


def setup_auth(tmp_path):
    auth = OwnerAuthenticator(tmp_path / "auth.sqlite", iterations=100_000)
    auth.register_owner("owner", "correct-horse-battery")
    session = auth.authenticate("owner", "correct-horse-battery")
    assert session is not None
    return auth, session


def test_ingest_chunks_and_preserves_provenance(tmp_path):
    auth, session = setup_auth(tmp_path)
    with KnowledgeIntegrationEngine(
        tmp_path / "integration.sqlite", chunk_size=100, overlap=10, authenticator=auth
    ) as engine:
        content = "A" * 250
        result = engine.ingest_text(
            title="Research note", content=content, provenance="user supplied",
            session_token=session.token,
        )
        assert result["duplicate"] is False
        assert result["chunk_count"] == 3
        chunks = engine.get_chunks(result["document"]["document_id"], session_token=session.token)
        assert chunks[0]["start_offset"] == 0
        assert chunks[-1]["end_offset"] == len(content)
        assert result["document"]["state"] == "INGESTED"
        assert result["document"]["provenance"] == "user supplied"
    auth.close()


def test_duplicate_content_is_deduplicated_by_hash(tmp_path):
    auth, session = setup_auth(tmp_path)
    with KnowledgeIntegrationEngine(tmp_path / "integration.sqlite", authenticator=auth) as engine:
        first = engine.ingest_text(title="One", content="same content", provenance="source A", session_token=session.token)
        second = engine.ingest_text(title="Two", content="same content", provenance="source B", session_token=session.token)
        assert second["duplicate"] is True
        assert second["document"]["document_id"] == first["document"]["document_id"]
        assert len(engine.list_documents(session_token=session.token)) == 1
    auth.close()


def test_no_graph_write_before_authenticated_explicit_approval(tmp_path):
    auth, session = setup_auth(tmp_path)
    graph = KnowledgeGraph(tmp_path / "graph.sqlite")
    with KnowledgeIntegrationEngine(tmp_path / "integration.sqlite", graph=graph, authenticator=auth) as engine:
        doc = engine.ingest_text(title="Note", content="A test note", provenance="manual", session_token=session.token)
        document_id = doc["document"]["document_id"]
        assert graph.get_node(document_id) is None
        with pytest.raises(ValueError):
            engine.approve_document(document_id, session_token=session.token)
        engine.mark_reviewed(document_id, session_token=session.token)
        engine.approve_document(document_id, session_token=session.token)
        assert graph.get_node(document_id)["kind"] == "source"
    graph.close()
    auth.close()


def test_claim_requires_reviewed_and_approved_source(tmp_path):
    auth, session = setup_auth(tmp_path)
    graph = KnowledgeGraph(tmp_path / "graph.sqlite")
    with KnowledgeIntegrationEngine(tmp_path / "integration.sqlite", graph=graph, authenticator=auth) as engine:
        doc = engine.ingest_text(title="Note", content="Claim source text", provenance="manual", session_token=session.token)
        document_id = doc["document"]["document_id"]
        with pytest.raises(ValueError):
            engine.add_candidate_claim(
                document_id, statement="Claim", scope="Scope", domain="test",
                session_token=session.token,
            )
        engine.mark_reviewed(document_id, session_token=session.token)
        claim_id = engine.add_candidate_claim(
            document_id, statement="Claim", scope="Scope", domain="test",
            session_token=session.token,
        )
        with pytest.raises(ValueError):
            engine.approve_claim(claim_id, session_token=session.token)
        engine.approve_document(document_id, session_token=session.token)
        approved = engine.approve_claim(claim_id, session_token=session.token)
        assert approved["state"] == "APPROVED"
        assert graph.get_node(claim_id)["kind"] == "claim"
        assert graph.neighborhood(document_id)[0]["relation"] == "derived_from"
    graph.close()
    auth.close()


def test_rejected_claim_never_enters_graph(tmp_path):
    auth, session = setup_auth(tmp_path)
    graph = KnowledgeGraph(tmp_path / "graph.sqlite")
    with KnowledgeIntegrationEngine(tmp_path / "integration.sqlite", graph=graph, authenticator=auth) as engine:
        doc = engine.ingest_text(title="Note", content="Text", provenance="manual", session_token=session.token)
        document_id = doc["document"]["document_id"]
        engine.mark_reviewed(document_id, session_token=session.token)
        claim_id = engine.add_candidate_claim(
            document_id, statement="No", scope="Scope", domain="test",
            session_token=session.token,
        )
        engine.reject_claim(claim_id, session_token=session.token)
        engine.approve_document(document_id, session_token=session.token)
        assert graph.get_node(claim_id) is None
    graph.close()
    auth.close()


def test_input_validation_and_archiving(tmp_path):
    auth, session = setup_auth(tmp_path)
    with KnowledgeIntegrationEngine(tmp_path / "integration.sqlite", authenticator=auth) as engine:
        with pytest.raises(ValueError):
            engine.ingest_text(title="", content="valid", provenance="manual", session_token=session.token)
        doc = engine.ingest_text(title="Note", content="valid", provenance="manual", session_token=session.token)
        document_id = doc["document"]["document_id"]
        archived = engine.archive_document(document_id, session_token=session.token)
        assert archived["state"] == "ARCHIVED"
        with pytest.raises(ValueError):
            engine.mark_reviewed(document_id, session_token=session.token)
    auth.close()


def test_forged_reviewer_and_session_cannot_change_knowledge_state(tmp_path):
    auth, session = setup_auth(tmp_path)
    with KnowledgeIntegrationEngine(tmp_path / "integration.sqlite", authenticator=auth) as engine:
        with pytest.raises(PermissionError):
            engine.ingest_text(
                title="Untrusted", content="Text", provenance="source",
                session_token="forged-session",
            )
        doc = engine.ingest_text(title="Note", content="Text", provenance="manual", session_token=session.token)
        document_id = doc["document"]["document_id"]
        with pytest.raises(PermissionError):
            engine.mark_reviewed(document_id, session_token="forged-session")
        with pytest.raises(PermissionError):
            engine.get_document(document_id, session_token="forged-session")
        with pytest.raises(PermissionError):
            engine.list_documents(session_token="forged-session")
        with pytest.raises(TypeError):
            engine.approve_document(document_id, reviewer="owner")
    auth.close()


def test_knowledge_database_is_bound_to_first_authenticated_owner(tmp_path):
    auth, session = setup_auth(tmp_path)
    auth.register_owner("second-owner", "another-correct-battery")
    second = auth.authenticate("second-owner", "another-correct-battery")
    assert second is not None
    with KnowledgeIntegrationEngine(tmp_path / "integration.sqlite", authenticator=auth) as engine:
        doc = engine.ingest_text(
            title="Private note", content="Owner-scoped knowledge record.",
            provenance="owner supplied", session_token=session.token,
        )
        document_id = doc["document"]["document_id"]
        with pytest.raises(PermissionError, match="bound to a different owner"):
            engine.mark_reviewed(document_id, session_token=second.token)
        with pytest.raises(PermissionError, match="bound to a different owner"):
            engine.get_document(document_id, session_token=second.token)
    auth.close()
