import pytest

from ishan_mehra.model_registry import (
    ModelRegistry, ModelRequest, ModelRouter, ModelSpec, MockModelAdapter,
)


def spec(model_id, **kwargs):
    defaults = dict(
        model_id=model_id, provider="local", capabilities=("chat", "summarize"),
        max_context_tokens=4096, privacy_level="public",
        cost_per_1k_tokens=0.0, enabled=True, configured=True,
    )
    defaults.update(kwargs)
    return ModelSpec(**defaults)


def test_router_selects_cheapest_eligible_and_fallback():
    registry = ModelRegistry()
    registry.register(spec("paid-ish", cost_per_1k_tokens=0.02))
    registry.register(spec("free-b", max_context_tokens=8192))
    registry.register(spec("free-a"))
    result = ModelRouter(registry).route(ModelRequest("chat"))
    assert result["selected_model"] == "free-b"
    assert result["fallback_chain"] == ["free-a"]


def test_router_respects_privacy_and_configuration():
    registry = ModelRegistry()
    registry.register(spec("public", privacy_level="public"))
    registry.register(spec("private", privacy_level="confidential"))
    registry.register(spec("not-configured", configured=False, privacy_level="confidential"))
    result = ModelRouter(registry).route(
        ModelRequest("chat", required_privacy="confidential")
    )
    assert result["selected_model"] == "private"


def test_router_blocks_cost_context_and_disabled_models():
    registry = ModelRegistry()
    registry.register(spec("expensive", cost_per_1k_tokens=1.0))
    registry.register(spec("small", max_context_tokens=8))
    registry.register(spec("disabled", enabled=False))
    result = ModelRouter(registry).route(ModelRequest("chat", estimated_input_tokens=100))
    assert result["status"] == "NO_ELIGIBLE_MODEL"
    assert result["selected_model"] is None


def test_preferred_model_is_first_when_eligible():
    registry = ModelRegistry()
    registry.register(spec("cheap"))
    registry.register(spec("preferred"))
    result = ModelRouter(registry).route(
        ModelRequest("chat", preferred_model_ids=("preferred",))
    )
    assert result["selected_model"] == "preferred"


def test_mock_adapter_is_explicitly_not_real_ai():
    model = spec("offline")
    assert MockModelAdapter().generate(prompt="hello", model=model).startswith("[MOCK:offline]")


def test_duplicate_and_invalid_model_rejected():
    registry = ModelRegistry()
    registry.register(spec("one"))
    with pytest.raises(ValueError):
        registry.register(spec("one"))
    with pytest.raises(ValueError):
        spec("bad", privacy_level="secret")
