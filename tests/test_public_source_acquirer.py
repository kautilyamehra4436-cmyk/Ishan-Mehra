import hashlib
from email.message import Message

import pytest

from ishan_mehra.public_source_acquirer import PublicSourceAcquirer


class FakeAcquirer(PublicSourceAcquirer):
    def __init__(self, responses, **kwargs):
        super().__init__(allowed_hosts={"research.example"}, **kwargs)
        self.responses = list(responses)
        self.checked = []

    def _resolve_public(self, host, port):
        self.checked.append((host, port))

    def _request_once(self, url):
        status, headers, body = self.responses.pop(0)
        return status, headers, body


def headers(content_type="text/plain", extra=None):
    result = Message()
    result["Content-Type"] = content_type
    for key, value in (extra or {}).items():
        result[key] = value
    return result


def test_fetch_plain_text_records_hash_and_provenance():
    body = "A useful research excerpt".encode()
    engine = FakeAcquirer([(200, headers(), body)])
    result = engine.fetch("https://research.example/paper")
    assert result["content"] == body.decode()
    assert result["content_hash"] == hashlib.sha256(body).hexdigest()
    assert result["verification_status"] == "UNVERIFIED_SOURCE_CONTENT"
    assert engine.checked == [("research.example", 443)]


def test_html_extractor_skips_script_style_and_reads_title():
    html = b"<html><title>Paper title</title><script>bad()</script><p>Visible evidence</p><style>x{}</style></html>"
    engine = FakeAcquirer([(200, headers("text/html"), html)])
    result = engine.fetch("https://research.example/article")
    assert result["title"] == "Paper title"
    assert "Visible evidence" in result["content"]
    assert "bad()" not in result["content"]


def test_redirect_is_revalidated_and_external_host_denied():
    engine = FakeAcquirer([
        (302, headers(extra={"Location": "https://outside.example/"}), b""),
    ])
    with pytest.raises(ValueError, match="not in allowed_hosts"):
        engine.fetch("https://research.example/start")


def test_relative_redirect_is_followed():
    engine = FakeAcquirer([
        (302, headers(extra={"Location": "/final"}), b""),
        (200, headers(), b"done"),
    ])
    result = engine.fetch("https://research.example/start")
    assert result["final_url"] == "https://research.example/final"
    assert result["redirect_count"] == 1


def test_https_only_and_host_allowlist_are_default():
    engine = FakeAcquirer([(200, headers(), b"ok")])
    with pytest.raises(ValueError, match="HTTPS"):
        engine.fetch("http://research.example/")
    with pytest.raises(ValueError, match="not in allowed_hosts"):
        engine.fetch("https://other.example/")


def test_credentials_and_nonstandard_ports_are_rejected():
    engine = FakeAcquirer([(200, headers(), b"ok")])
    with pytest.raises(ValueError):
        engine.fetch("https://user:pass@research.example/")
    with pytest.raises(ValueError, match="standard"):
        engine.fetch("https://research.example:8443/")


def test_unsupported_pdf_and_http_errors_are_rejected():
    engine = FakeAcquirer([(200, headers("application/pdf"), b"%PDF")])
    with pytest.raises(ValueError, match="unsupported content type"):
        engine.fetch("https://research.example/file.pdf")
    engine = FakeAcquirer([(404, headers(), b"")])
    with pytest.raises(ValueError, match="HTTP status 404"):
        engine.fetch("https://research.example/missing")


def test_redirect_limit_and_empty_response_are_rejected():
    engine = FakeAcquirer([
        (302, headers(extra={"Location": "/again"}), b""),
    ], max_redirects=0)
    with pytest.raises(ValueError, match="redirect limit"):
        engine.fetch("https://research.example/start")
    engine = FakeAcquirer([(200, headers(), b"")])
    with pytest.raises(ValueError, match="empty body"):
        engine.fetch("https://research.example/empty")


def test_fetch_handoff_keeps_gate6_document_unapproved(tmp_path):
    from ishan_mehra.knowledge_integration import KnowledgeIntegrationEngine
    from ishan_mehra.owner_auth import OwnerAuthenticator

    auth = OwnerAuthenticator(tmp_path / "auth.sqlite", iterations=100_000)
    auth.register_owner("owner", "correct-horse-battery")
    session = auth.authenticate("owner", "correct-horse-battery")
    assert session is not None
    engine = FakeAcquirer([(200, headers(), b"research text")])
    with KnowledgeIntegrationEngine(tmp_path / "integration.sqlite", authenticator=auth) as gate6:
        result = engine.fetch_into_gate6(
            "https://research.example/paper", gate6, session_token=session.token,
        )
        assert result["ingestion"]["document"]["state"] == "INGESTED"
        assert "content_hash" in result["fetch"]
    auth.close()
