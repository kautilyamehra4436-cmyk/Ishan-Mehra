import pytest

from ishan_mehra.research_engine import ResearchEngine


def add_source(engine, source_id, group, rating=4, **kwargs):
    return engine.add_source(
        source_id=source_id, title=f"Source {source_id}", source_type="academic",
        quality_rating=rating, quality_reason="manual test rating",
        independence_group=group, **kwargs
    )


def test_claim_without_evidence_is_insufficient(tmp_path):
    with ResearchEngine(tmp_path / "research.sqlite") as engine:
        claim = engine.add_claim(
            statement="A testable statement", scope="In the defined sample",
            domain="science"
        )
        result = engine.evaluate_claim(claim)
        assert result["status"] == "INSUFFICIENT_EVIDENCE"
        assert result["evidence_balance"] is None


def test_support_and_contradiction_are_reported_as_mixed(tmp_path):
    with ResearchEngine(tmp_path / "research.sqlite") as engine:
        claim = engine.add_claim(statement="Claim", scope="Scope", domain="history")
        a = add_source(engine, "source-a", "publisher-a", rating=5)
        b = add_source(engine, "source-b", "publisher-b", rating=3)
        engine.attach_evidence(claim_id=claim, source_id=a, relation="supports", rationale="Directly supports")
        engine.attach_evidence(claim_id=claim, source_id=b, relation="contradicts", rationale="Counterexample")
        result = engine.evaluate_claim(claim)
        assert result["status"] == "MIXED_EVIDENCE"
        assert result["evidence_balance"] == 0.25
        assert result["supporting_independent_groups"] == 1
        assert result["contradicting_independent_groups"] == 1


def test_same_independence_group_is_not_double_counted(tmp_path):
    with ResearchEngine(tmp_path / "research.sqlite") as engine:
        claim = engine.add_claim(statement="Claim", scope="Scope", domain="science")
        a = add_source(engine, "a", "same-origin", rating=3)
        b = add_source(engine, "b", "same-origin", rating=5)
        engine.attach_evidence(claim_id=claim, source_id=a, relation="supports", rationale="Evidence A")
        engine.attach_evidence(claim_id=claim, source_id=b, relation="supports", rationale="Syndicated version B")
        result = engine.evaluate_claim(claim)
        assert result["support_weight"] == 5
        assert result["supporting_independent_groups"] == 1


def test_contextual_source_does_not_change_evidence_balance(tmp_path):
    with ResearchEngine(tmp_path / "research.sqlite") as engine:
        claim = engine.add_claim(statement="Claim", scope="Scope", domain="language")
        source = add_source(engine, "context", "context-group")
        engine.attach_evidence(claim_id=claim, source_id=source, relation="contextualizes", rationale="Background only")
        result = engine.evaluate_claim(claim)
        assert result["status"] == "INSUFFICIENT_EVIDENCE"
        assert result["contextual_sources"] == 1


def test_duplicate_evidence_link_is_rejected(tmp_path):
    with ResearchEngine(tmp_path / "research.sqlite") as engine:
        claim = engine.add_claim(statement="Claim", scope="Scope", domain="science")
        source = add_source(engine, "source", "group")
        engine.attach_evidence(claim_id=claim, source_id=source, relation="supports", rationale="Evidence")
        with pytest.raises(Exception):
            engine.attach_evidence(claim_id=claim, source_id=source, relation="contradicts", rationale="Conflicting relink")


def test_unknown_source_or_claim_is_rejected(tmp_path):
    with ResearchEngine(tmp_path / "research.sqlite") as engine:
        claim = engine.add_claim(statement="Claim", scope="Scope", domain="science")
        with pytest.raises(Exception):
            engine.attach_evidence(claim_id=claim, source_id="missing", relation="supports", rationale="No source")
        with pytest.raises(Exception):
            engine.evaluate_claim("missing")


def test_invalid_source_quality_and_relation_rejected(tmp_path):
    with ResearchEngine(tmp_path / "research.sqlite") as engine:
        with pytest.raises(ValueError):
            add_source(engine, "bad", "g", rating=9)
        claim = engine.add_claim(statement="Claim", scope="Scope", domain="science")
        source = add_source(engine, "ok", "g")
        with pytest.raises(ValueError):
            engine.attach_evidence(claim_id=claim, source_id=source, relation="proves", rationale="Unsupported relation")


def test_search_and_report_export(tmp_path):
    with ResearchEngine(tmp_path / "research.sqlite") as engine:
        claim = engine.add_claim(statement="Language change over time", scope="Historical corpus", domain="linguistics")
        assert engine.search_claims("Language")[0]["claim_id"] == claim
        assert '"interpretation_limit"' in engine.export_claim_report(claim)
