import json
import pytest

from ishan_mehra.multi_source_verification import MultiSourceVerificationEngine


def register(engine, sid, group, url, rating=4, content_hash=None):
    return engine.add_source(
        source_id=sid, title=f"Source {sid}", source_type="academic",
        quality_rating=rating, quality_reason="manually reviewed",
        independence_group=group, locator=url, content_hash=content_hash,
    )


def test_multiple_sources_and_host_lineage_are_reported(tmp_path):
    with MultiSourceVerificationEngine(tmp_path / "cross.sqlite") as engine:
        claim = engine.add_claim(statement="Claim", scope="Defined scope", domain="science")
        a = register(engine, "a", "origin-one", "https://alpha.example/paper")
        b = register(engine, "b", "origin-two", "https://beta.example/report")
        engine.link_evidence(claim_id=claim, source_id=a, relation="supports", rationale="Direct support")
        engine.link_evidence(claim_id=claim, source_id=b, relation="contradicts", rationale="Counterevidence")
        result = engine.verify_claim(claim)
        summary = result["cross_source_summary"]
        assert result["status"] == "MIXED_EVIDENCE"
        assert summary["distinct_source_records"] == 2
        assert summary["distinct_hostnames"] == 2
        assert summary["declared_independence_groups"] == 2


def test_same_declared_origin_not_double_counted_even_across_hosts(tmp_path):
    with MultiSourceVerificationEngine(tmp_path / "cross.sqlite") as engine:
        claim = engine.add_claim(statement="Claim", scope="Scope", domain="history")
        a = register(engine, "a", "same-publisher-wire", "https://one.example/a", 3)
        b = register(engine, "b", "same-publisher-wire", "https://two.example/b", 5)
        engine.link_evidence(claim_id=claim, source_id=a, relation="supports", rationale="Copy A")
        engine.link_evidence(claim_id=claim, source_id=b, relation="supports", rationale="Syndicated copy B")
        result = engine.verify_claim(claim)
        assert result["support_weight"] == 5
        assert result["supporting_independent_groups"] == 1
        assert result["cross_source_summary"]["distinct_hostnames"] == 2


def test_same_host_can_be_separate_records_but_grouping_is_explicit(tmp_path):
    with MultiSourceVerificationEngine(tmp_path / "cross.sqlite") as engine:
        claim = engine.add_claim(statement="Claim", scope="Scope", domain="science")
        a = register(engine, "a", "journal-series", "https://journal.example/a")
        b = register(engine, "b", "journal-series", "https://journal.example/b")
        engine.link_evidence(claim_id=claim, source_id=a, relation="supports", rationale="A")
        engine.link_evidence(claim_id=claim, source_id=b, relation="supports", rationale="B")
        result = engine.verify_claim(claim)
        assert result["cross_source_summary"]["distinct_hostnames"] == 1
        assert result["supporting_independent_groups"] == 1


def test_source_group_is_required_and_url_domain_is_conservative(tmp_path):
    with MultiSourceVerificationEngine(tmp_path / "cross.sqlite") as engine:
        with pytest.raises(ValueError):
            engine.add_source(title="No group", source_type="other", quality_rating=3,
                              quality_reason="reviewed", independence_group=" ")
        assert engine.canonical_domain("https://WWW.Example.org/path") == "www.example.org"
        assert engine.canonical_domain("file:///tmp/a") is None
        assert engine.canonical_domain(None) is None


def test_only_registered_sources_can_be_linked(tmp_path):
    with MultiSourceVerificationEngine(tmp_path / "cross.sqlite") as engine:
        claim = engine.add_claim(statement="Claim", scope="Scope", domain="science")
        with pytest.raises(KeyError):
            engine.link_evidence(claim_id=claim, source_id="missing",
                                 relation="supports", rationale="Not registered")


def test_report_export_is_machine_readable_and_has_limitations(tmp_path):
    with MultiSourceVerificationEngine(tmp_path / "cross.sqlite") as engine:
        claim = engine.add_claim(statement="Claim", scope="Scope", domain="science")
        register(engine, "source", "origin", "https://source.example/article")
        report = json.loads(engine.export_report(claim))
        assert report["status"] == "INSUFFICIENT_EVIDENCE"
        assert "do not prove independent origins" in report["cross_source_summary"]["warning"]
        assert report["interpretation_limit"]
