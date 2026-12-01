import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from ishan_mehra.model_registry import ModelRegistry, ModelRequest, ModelSpec, MockModelAdapter
from ishan_mehra.ollama_adapter import ModelGateway, OllamaAdapter


class OllamaFixtureHandler(BaseHTTPRequestHandler):
    requests = []

    def do_GET(self):
        if self.path == "/redirect":
            self.send_response(302)
            self.send_header("Location", "http://example.com/collect")
            self.end_headers()
            return
        if self.path != "/api/tags":
            self.send_error(404)
            return
        body = json.dumps({"models": [{"name": "test-model:latest"}]}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        payload = json.loads(self.rfile.read(length))
        self.requests.append(payload)
        body = json.dumps({"message": {"content": "Local fixture response"}}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_):
        pass


@pytest.fixture
def ollama_server():
    OllamaFixtureHandler.requests = []
    server = HTTPServer(("127.0.0.1", 0), OllamaFixtureHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        thread.join(timeout=2)
        server.server_close()


def ollama_spec():
    return ModelSpec(
        model_id="test-model:latest", provider="ollama",
        capabilities=("chat", "summarize"), max_context_tokens=4096,
        privacy_level="confidential", cost_per_1k_tokens=0.0,
        enabled=True, configured=True, adapter_key="ollama",
    )


def test_ollama_endpoint_rejects_remote_and_credential_urls():
    with pytest.raises(ValueError):
        OllamaAdapter("http://example.com:11434")
    with pytest.raises(ValueError):
        OllamaAdapter("http://user:pass@127.0.0.1:11434")
    with pytest.raises(ValueError):
        OllamaAdapter("https://127.0.0.1:11434")


def test_health_check_and_real_http_protocol_call_against_local_fixture(ollama_server):
    adapter = OllamaAdapter(ollama_server)
    assert adapter.health_check(model_id="test-model:latest")["status"] == "READY"
    assert adapter.health_check(model_id="missing")["status"] == "MODEL_NOT_INSTALLED"
    output = adapter.generate(prompt="Explain a simple test", model=ollama_spec())
    assert output == "Local fixture response"
    assert OllamaFixtureHandler.requests[0]["stream"] is False
    assert OllamaFixtureHandler.requests[0]["model"] == "test-model:latest"


def test_gateway_routes_and_invokes_registered_ollama_adapter(ollama_server):
    registry = ModelRegistry()
    registry.register(ollama_spec())
    gateway = ModelGateway(registry, {"ollama": OllamaAdapter(ollama_server)})
    result = gateway.generate(
        request=ModelRequest(
            "chat", required_privacy="confidential",
            max_cost_per_1k_tokens=0.0, preferred_model_ids=("test-model:latest",)
        ),
        prompt="Hello",
    )
    assert result["status"] == "SUCCEEDED"
    assert result["generated"] is True
    assert result["model_id"] == "test-model:latest"
    assert result["output"] == "Local fixture response"


def test_gateway_fails_closed_when_no_model_is_eligible():
    registry = ModelRegistry()
    registry.register(ollama_spec())
    gateway = ModelGateway(registry, {})
    result = gateway.generate(
        request=ModelRequest("chat", required_privacy="confidential", max_cost_per_1k_tokens=0.0),
        prompt="hello",
    )
    assert result["status"] == "PROVIDER_ERROR"
    assert result["generated"] is False


def test_gateway_can_use_explicit_mock_only_for_tests():
    registry = ModelRegistry()
    spec = ModelSpec(
        model_id="mock", provider="test", capabilities=("chat",),
        max_context_tokens=1000, configured=True, adapter_key="mock"
    )
    registry.register(spec)
    result = ModelGateway(registry, {"mock": MockModelAdapter()}).generate(
        request=ModelRequest("chat"), prompt="hello"
    )
    assert result["status"] == "SUCCEEDED"
    assert result["output"].startswith("[MOCK:mock]")


def test_adapter_never_follows_redirects(ollama_server):
    adapter = OllamaAdapter(ollama_server)
    with pytest.raises(RuntimeError, match="HTTP error: 302"):
        adapter._request("/redirect")
