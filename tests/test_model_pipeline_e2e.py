from ishan_mehra.model_registry import ModelRegistry, ModelRequest, ModelSpec, MockModelAdapter
from ishan_mehra.ollama_adapter import ModelGateway


def test_research_pipeline_can_call_explicitly_registered_model_adapter():
    registry = ModelRegistry()
    model = ModelSpec(
        model_id="test-research-model", provider="test",
        capabilities=("research_synthesis",), max_context_tokens=8000,
        privacy_level="internal", cost_per_1k_tokens=0.0,
        enabled=True, configured=True, adapter_key="mock",
    )
    registry.register(model)
    gateway = ModelGateway(registry, {"mock": MockModelAdapter()})
    routed = gateway.generate(
        request=ModelRequest(
            capability="research_synthesis",
            estimated_input_tokens=100,
            max_cost_per_1k_tokens=0.0,
            required_privacy="internal",
        ),
        prompt="Summarize the reviewed evidence without inventing facts.",
    )
    assert routed["status"] == "SUCCEEDED"
    assert routed["generated"] is True
    assert "reviewed evidence" in routed["output"]
    assert routed["model_id"] == "test-research-model"
