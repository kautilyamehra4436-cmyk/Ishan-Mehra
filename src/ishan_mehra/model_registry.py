"""Metadata-only model registry and deterministic model routing.

No provider SDK, network access, credentials, or paid API is used here.
A real provider adapter must be separately implemented and security-reviewed.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol


PRIVACY_LEVELS = {"public": 0, "internal": 1, "confidential": 2}


@dataclass(frozen=True)
class ModelSpec:
    model_id: str
    provider: str
    capabilities: tuple[str, ...]
    max_context_tokens: int
    privacy_level: str = "public"
    cost_per_1k_tokens: float | None = 0.0
    enabled: bool = True
    configured: bool = False
    adapter_key: str = "mock"

    def __post_init__(self) -> None:
        if not self.model_id.strip() or not self.provider.strip():
            raise ValueError("model_id and provider are required")
        if not self.capabilities or any(not x.strip() for x in self.capabilities):
            raise ValueError("at least one capability is required")
        if not isinstance(self.max_context_tokens, int) or isinstance(self.max_context_tokens, bool) or self.max_context_tokens < 1:
            raise ValueError("max_context_tokens must be a positive integer")
        if self.privacy_level not in PRIVACY_LEVELS:
            raise ValueError("unsupported privacy_level")
        if self.cost_per_1k_tokens is not None and self.cost_per_1k_tokens < 0:
            raise ValueError("cost cannot be negative")


class ModelRegistry:
    def __init__(self) -> None:
        self._models: dict[str, ModelSpec] = {}

    def register(self, spec: ModelSpec) -> None:
        if not isinstance(spec, ModelSpec):
            raise TypeError("ModelSpec required")
        if spec.model_id in self._models:
            raise ValueError(f"model already registered: {spec.model_id}")
        self._models[spec.model_id] = spec

    def get(self, model_id: str) -> ModelSpec | None:
        return self._models.get(model_id)

    def list(self) -> tuple[ModelSpec, ...]:
        return tuple(self._models[key] for key in sorted(self._models))


@dataclass(frozen=True)
class ModelRequest:
    capability: str
    estimated_input_tokens: int = 1
    max_cost_per_1k_tokens: float = 0.0
    required_privacy: str = "public"
    preferred_model_ids: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not self.capability.strip():
            raise ValueError("capability required")
        if self.estimated_input_tokens < 1:
            raise ValueError("estimated_input_tokens must be positive")
        if self.max_cost_per_1k_tokens < 0:
            raise ValueError("cost ceiling cannot be negative")
        if self.required_privacy not in PRIVACY_LEVELS:
            raise ValueError("unsupported required_privacy")


class ModelRouter:
    """Select only enabled, explicitly configured adapters within request limits."""

    def __init__(self, registry: ModelRegistry) -> None:
        self.registry = registry

    def route(self, request: ModelRequest) -> dict[str, Any]:
        candidates = []
        for spec in self.registry.list():
            if not spec.enabled or not spec.configured:
                continue
            if request.capability not in spec.capabilities:
                continue
            if spec.max_context_tokens < request.estimated_input_tokens:
                continue
            if PRIVACY_LEVELS[spec.privacy_level] < PRIVACY_LEVELS[request.required_privacy]:
                continue
            if spec.cost_per_1k_tokens is None or spec.cost_per_1k_tokens > request.max_cost_per_1k_tokens:
                continue
            candidates.append(spec)

        preferred = {model_id: index for index, model_id in enumerate(request.preferred_model_ids)}
        candidates.sort(key=lambda item: (
            preferred.get(item.model_id, len(preferred)),
            item.cost_per_1k_tokens,
            -item.max_context_tokens,
            item.model_id,
        ))
        if not candidates:
            return {
                "selected_model": None,
                "fallback_chain": [],
                "status": "NO_ELIGIBLE_MODEL",
                "reason": "No enabled, configured model satisfies capability, context, privacy and cost constraints.",
            }
        return {
            "selected_model": candidates[0].model_id,
            "fallback_chain": [item.model_id for item in candidates[1:]],
            "status": "ROUTED",
            "reason": "Deterministic policy match; no model was invoked.",
        }


class ModelAdapter(Protocol):
    def generate(self, *, prompt: str, model: ModelSpec) -> str: ...


class MockModelAdapter:
    """Offline test adapter. It echoes a marker and is not an AI model."""

    def generate(self, *, prompt: str, model: ModelSpec) -> str:
        if not isinstance(prompt, str) or not prompt.strip():
            raise ValueError("prompt required")
        return f"[MOCK:{model.model_id}] {prompt.strip()}"
