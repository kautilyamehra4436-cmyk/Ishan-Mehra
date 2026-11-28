import pytest
from ishan_mehra.knowledge import KnowledgeGraph

def test_link_rejects_missing_source_and_target(tmp_path):
    graph = KnowledgeGraph(tmp_path / "graph.sqlite")
    graph.add_node("known", "source", "Known", "body", "test fixture")
    with pytest.raises(ValueError, match="unknown source node"):
        graph.link("missing", "supports", "known")
    with pytest.raises(ValueError, match="unknown target node"):
        graph.link("known", "supports", "missing")
    graph.close()

def test_link_rejects_unknown_relation_before_database_write(tmp_path):
    graph = KnowledgeGraph(tmp_path / "graph.sqlite")
    graph.add_node("a", "source", "A", "body", "test fixture")
    graph.add_node("b", "claim", "B", "body", "test fixture")
    with pytest.raises(ValueError, match="unsupported relation"):
        graph.link("a", "invented_relation", "b")
    graph.close()
