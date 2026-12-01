"""Zero-cost local Ollama adapter and model gateway.

The adapter talks only to a loopback Ollama server. It never sends prompts to
remote hosts, never reads credentials, and uses the standard library only.
"""
from __future__ import annotations

import ipaddress
import json
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

from .model_registry import ModelAdapter, ModelRegistry, ModelRequest, ModelRouter, ModelSpec


class OllamaAdapter:
    """Invoke an Ollama chat model on the same device via loopback HTTP."""

    def __init__(self, base_url: str = "http://127.0.0.1:11434", *, timeout: int = 60,
                 max_response_bytes: int = 2_000_000):
        parsed = urlsplit(base_url)
        if (
            parsed.scheme != "http" or parsed.hostname is None
            or parsed.username is not None or parsed.password is not None
            or parsed.query or parsed.fragment or parsed.path not in {"", "/"}
        ):
            raise ValueError("Ollama endpoint must be a plain loopback HTTP URL")
        try:
            address = ipaddress.ip_address(parsed.hostname)
        except ValueError as exc:
            raise ValueError("Ollama endpoint must use a literal loopback IP address") from exc
        if not address.is_loopback:
            raise ValueError("Ollama endpoint must use a loopback IP address")
        # IP literals avoid DNS rebinding between validation and the HTTP request.
        try:
            port = parsed.port or 11434
        except ValueError as exc:
            raise ValueError("Ollama endpoint port is invalid") from exc
        if not 1 <= port <= 65535:
            raise ValueError("Ollama endpoint port must be between 1 and 65535")
        if not isinstance(timeout, int) or isinstance(timeout, bool) or not 1 <= timeout <= 120:
            raise ValueError("timeout must be between 1 and 120 seconds")
        if not isinstance(max_response_bytes, int) or isinstance(max_response_bytes, bool) or not 1024 <= max_response_bytes <= 10_000_000:
            raise ValueError("max_response_bytes must be between 1024 and 10000000")
        host = f"[{address}]" if address.version == 6 else str(address)
        self.base_url = f"http://{host}:{port}"
        self.timeout = timeout
        self.max_response_bytes = max_response_bytes

    def _request(self, path: str, *, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        data = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
        request = Request(
            self.base_url + path,
            data=data,
            headers={"Accept": "application/json", **({"Content-Type": "application/json"} if data is not None else {})},
            method="GET" if data is None else "POST",
        )
        class RejectRedirects(HTTPRedirectHandler):
            def redirect_request(self, req, fp, code, msg, headers, newurl):
                return None

        # Disable environment proxies and redirects: prompt bytes must stay on loopback.
        opener = build_opener(ProxyHandler({}), RejectRedirects())
        try:
            with opener.open(request, timeout=self.timeout) as response:
                body = response.read(self.max_response_bytes + 1)
                if len(body) > self.max_response_bytes:
                    raise RuntimeError("Ollama response exceeded configured size limit")
        except HTTPError as exc:
            raise RuntimeError(f"Ollama HTTP error: {exc.code}") from None
        except (URLError, TimeoutError, OSError) as exc:
            raise RuntimeError(f"Ollama connection failed: {type(exc).__name__}") from None
        try:
            result = json.loads(body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise RuntimeError("Ollama returned invalid JSON") from None
        if not isinstance(result, dict):
            raise RuntimeError("Ollama returned an unexpected response shape")
        return result

    def health_check(self, *, model_id: str | None = None) -> dict[str, Any]:
        result = self._request("/api/tags")
        models = result.get("models", [])
        if not isinstance(models, list):
            raise RuntimeError("Ollama model list has an invalid shape")
        names = [
            item.get("name") or item.get("model")
            for item in models if isinstance(item, dict)
        ]
        return {
            "status": "READY" if model_id is None or model_id in names else "MODEL_NOT_INSTALLED",
            "model_id": model_id,
            "installed_models": names,
            "endpoint": self.base_url,
        }

    def generate(self, *, prompt: str, model: ModelSpec) -> str:
        if not isinstance(prompt, str) or not prompt.strip():
            raise ValueError("prompt required")
        if len(prompt) > 100_000:
            raise ValueError("prompt exceeds 100000 character limit")
        if model.provider != "ollama" or model.adapter_key != "ollama":
            raise ValueError("ModelSpec is not configured for Ollama")
        health = self.health_check(model_id=model.model_id)
        if health["status"] != "READY":
            raise RuntimeError(f"configured Ollama model is not installed: {model.model_id}")
        result = self._request("/api/chat", payload={
            "model": model.model_id,
            "messages": [{"role": "user", "content": prompt}],
            "stream": False,
        })
        message = result.get("message")
        content = message.get("content") if isinstance(message, dict) else None
        if not isinstance(content, str) or not content.strip():
            raise RuntimeError("Ollama response did not contain message content")
        return content.strip()


class ModelGateway:
    """Route a request and invoke only explicitly registered adapters."""

    def __init__(self, registry: ModelRegistry, adapters: dict[str, ModelAdapter]):
        self.registry = registry
        self.router = ModelRouter(registry)
        self.adapters = dict(adapters)

    def generate(self, *, request: ModelRequest, prompt: str) -> dict[str, Any]:
        if not isinstance(prompt, str) or not prompt.strip():
            raise ValueError("prompt required")
        route = self.router.route(request)
        if route["status"] != "ROUTED":
            return {"status": "NO_ELIGIBLE_MODEL", "generated": False, "route": route}
        attempted = []
        for model_id in [route["selected_model"], *route["fallback_chain"]]:
            spec = self.registry.get(model_id)
            adapter = self.adapters.get(spec.adapter_key) if spec else None
            if spec is None or adapter is None:
                attempted.append({"model_id": model_id, "status": "NO_ADAPTER"})
                continue
            try:
                output = adapter.generate(prompt=prompt, model=spec)
                if not isinstance(output, str) or not output.strip():
                    raise RuntimeError("adapter returned empty output")
                return {
                    "status": "SUCCEEDED",
                    "generated": True,
                    "model_id": model_id,
                    "provider": spec.provider,
                    "output": output,
                    "attempted": attempted + [{"model_id": model_id, "status": "SUCCEEDED"}],
                    "route": route,
                }
            except Exception as exc:
                attempted.append({
                    "model_id": model_id,
                    "status": "FAILED",
                    "error_type": type(exc).__name__,
                })
        return {
            "status": "PROVIDER_ERROR",
            "generated": False,
            "attempted": attempted,
            "route": route,
        }
