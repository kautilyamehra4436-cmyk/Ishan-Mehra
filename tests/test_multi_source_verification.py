import json
import pytest

from ishan_mehra.multi_source_verification import MultiSourceVerificationEngine
from ishan_mehra.owner_auth import OwnerAuthenticator


class CrossVerificationContext:
    def __init__(self, path):
        self.path = path

    def __enter__(self):
        self.auth = OwnerAuthenticator(str(self.path) + ".auth.sqlite", iterations=100_000)
        self.auth.register_owner("owner", "correct-horse-battery")
        self.session = self.auth.authenticate("owner", "correct-horse-battery")
        assert self.session is not None
        self.session_token = self.session.token
        self.engine = MultiSourceVerificationEngine(self.path, authenticator=self.auth)
        return self

    def __getattr__(self, name):
        return getattr(self.engine, name)

    def __exit__(self, *_):
        self.engine.close()
        self.auth.close()


def register(engine, sid, group, url, rating=4, content_hash=None):
    return engine.add_source(
        session_token=engine.session_token,
        source_id=sid, title=f"Source {sid}", source_type="academic",
        quality_rating=rating, quality_reason="manually reviewed",
        independence_group=group, locator=url, content_hash=content_hash,
    )


def test_multiple_sources_and_host_lineage_are_reported(tmp_path):
    with CrossVerificationContext(tmp_path / "cross.sqlite") as engine:
        claim = engine.add_claim(session_token=engine.session_token, statement="Claim", scope="Defined scope", domain="science")
        a = register(engine, "a", "origin-one", "https://alpha.example/paper")
        b = register(engine, "b", "origin-two", "https://beta.example/report")
        engine.link_evidence(session_token=engine.session_token, claim_id=claim, source_id=a, relation="supports", rationale="Direct support")
        engine.link_evidence(session_token=engine.session_token, claim_id=claim, source_id=b, relation="contradicts", rationale="Counterevidence")
        result = engine.verify_claim(claim, session_token=engine.session_token)
        summary = result["cross_source_summary"]
        assert result["status"] == "MIXED_EVIDENCE"
        assert summary["distinct_source_records"] == 2
        assert summary["distinct_hostnames"] == 2
        assert summary["declared_independence_groups"] == 2


def test_same_declared_origin_not_double_counted_even_across_hosts(tmp_path):
    with CrossVerificationContext(tmp_path / "cross.sqlite") as engine:
        claim = engine.add_claim(session_token=engine.session_token, statement="Claim", scope="Scope", domain="history")
        a = register(engine, "a", "same-publisher-wire", "https://one.example/a", 3)
        b = register(engine, "b", "same-publisher-wire", "https://two.example/b", 5)
        engine.link_evidence(session_token=engine.session_token, claim_id=claim, source_id=a, relation="supports", rationale="Copy A")
        engine.link_evidence(session_token=engine.session_token, claim_id=claim, source_id=b, relation="supports", rationale="Syndicated copy B")
        result = engine.verify_claim(claim, session_token=engine.session_token)
        assert result["support_weight"] == 5
        assert result["supporting_independent_groups"] == 1
        assert result["cross_source_summary"]["distinct_hostnames"] == 2


def test_same_host_can_be_separate_records_but_grouping_is_explicit(tmp_path):
    with CrossVerificationContext(tmp_path / "cross.sqlite") as engine:
        claim = engine.add_claim(session_token=engine.session_token, statement="Claim", scope="Scope", domain="science")
        a = register(engine, "a", "journal-series", "https://journal.example/a")
        b = register(engine, "b", "journal-series", "https://journal.example/b")
        engine.link_evidence(session_token=engine.session_token, claim_id=claim, source_id=a, relation="supports", rationale="A")
        engine.link_evidence(session_token=engine.session_token, claim_id=claim, source_id=b, relation="supports", rationale="B")
        result = engine.verify_claim(claim, session_token=engine.session_token)
        assert result["cross_source_summary"]["distinct_hostnames"] == 1
        assert result["supporting_independent_groups"] == 1


def test_source_group_is_required_and_url_domain_is_conservative(tmp_path):
    with CrossVerificationContext(tmp_path / "cross.sqlite") as engine:
        with pytest.raises(ValueError):
            engine.add_source(session_token=engine.session_token, title="No group", source_type="other", quality_rating=3,
                              quality_reason="reviewed", independence_group=" ")
        assert engine.canonical_domain("https://WWW.Example.org/path") == "www.example.org"
        assert engine.canonical_domain("file:///tmp/a") is None
        assert engine.canonical_domain(None) is None


def test_only_registered_sources_can_be_linked(tmp_path):
    with CrossVerificationContext(tmp_path / "cross.sqlite") as engine:
        claim = engine.add_claim(session_token=engine.session_token, statement="Claim", scope="Scope", domain="science")
        with pytest.raises(KeyError):
            engine.link_evidence(session_token=engine.session_token, claim_id=claim, source_id="missing",
                                 relation="supports", rationale="Not registered")


def test_report_export_is_machine_readable_and_has_limitations(tmp_path):
    with CrossVerificationContext(tmp_path / "cross.sqlite") as engine:
        claim = engine.add_claim(session_token=engine.session_token, statement="Claim", scope="Scope", domain="science")
        register(engine, "source", "origin", "https://source.example/article")
        report = json.loads(engine.export_report(claim, session_token=engine.session_token))
        assert report["status"] == "INSUFFICIENT_EVIDENCE"
        assert "do not prove independent origins" in report["cross_source_summary"]["warning"]
        assert report["interpretation_limit"]


def test_cross_source_database_rejects_cross_owner_verification(tmp_path):
    auth = OwnerAuthenticator(tmp_path / "auth.sqlite", iterations=100_000)
    auth.register_owner("owner-a", "correct-horse-battery")
    auth.register_owner("owner-b", "another-correct-battery")
    owner_a = auth.authenticate("owner-a", "correct-horse-battery")
    owner_b = auth.authenticate("owner-b", "another-correct-battery")
    assert owner_a is not None and owner_b is not None
    with MultiSourceVerificationEngine(tmp_path / "cross.sqlite", authenticator=auth) as engine:
        claim = engine.add_claim(
            session_token=owner_a.token, statement="Owner A claim",
            scope="Private scope", domain="research",
        )
        with pytest.raises(PermissionError, match="bound to a different owner"):
            engine.verify_claim(claim, session_token=owner_b.token)
    auth.close()
