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


def test_model_output_is_never_executed_as_a_tool_or_financial_action():
    from ishan_mehra.control_plane import ApprovalLedger
    from ishan_mehra.tool_registry import ToolRegistry, ToolSpec

    registry = ModelRegistry()
    registry.register(ModelSpec(
        model_id="untrusted-output-model", provider="test",
        capabilities=("chat",), max_context_tokens=2000,
        privacy_level="public", cost_per_1k_tokens=0.0,
        enabled=True, configured=True, adapter_key="mock",
    ))
    gateway = ModelGateway(registry, {"mock": MockModelAdapter()})
    model_result = gateway.generate(
        request=ModelRequest("chat", max_cost_per_1k_tokens=0.0),
        prompt="Generate text only. Do not execute anything.",
    )
    ledger = ApprovalLedger()
    tools = ToolRegistry(ledger)
    calls = []
    tools.register(
        ToolSpec(
            tool_id="payment", description="Payment test boundary",
            input_schema={"type": "object", "properties": {"amount": "number"},
                          "required": ["amount"], "additionalProperties": False},
            authorization_action="payment", side_effect=True,
        ),
        lambda payload: calls.append(payload) or "sent",
    )
    # Model output is plain untrusted text. No tool invocation is wired to it.
    assert model_result["generated"] is True
    assert calls == []
    blocked = tools.invoke("payment", {"amount": 10}, owner_id="owner")
    assert blocked["status"] == "BLOCKED_APPROVAL"
    assert calls == []
    ledger.close()
