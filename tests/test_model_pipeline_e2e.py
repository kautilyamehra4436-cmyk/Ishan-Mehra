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


def test_model_output_is_never_executed_as_a_tool_or_financial_action(tmp_path):
    from ishan_mehra.control_plane import ApprovalLedger
    from ishan_mehra.owner_auth import OwnerAuthenticator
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
    auth = OwnerAuthenticator(tmp_path / "auth.sqlite", iterations=100_000)
    auth.register_owner("owner", "correct-horse-battery")
    session = auth.authenticate("owner", "correct-horse-battery")
    assert session is not None
    ledger = ApprovalLedger(tmp_path / "ledger.sqlite", authenticator=auth)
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
    blocked = tools.invoke("payment", {"amount": 10}, session_token="forged-session")
    assert blocked["status"] == "BLOCKED_AUTHENTICATION"
    assert calls == []
    ledger.close()
    auth.close()


def test_model_gateway_to_gate9_to_gate6_human_approval_pipeline(tmp_path):
    import json
    from ishan_mehra.claim_extraction import ClaimExtractionEngine
    from ishan_mehra.knowledge import KnowledgeGraph
    from ishan_mehra.knowledge_integration import KnowledgeIntegrationEngine
    from ishan_mehra.owner_auth import OwnerAuthenticator

    auth = OwnerAuthenticator(tmp_path / "owner-auth.sqlite", iterations=100_000)
    auth.register_owner("owner-test", "correct-horse-battery")
    owner_session = auth.authenticate("owner-test", "correct-horse-battery")
    assert owner_session is not None

    sentence = "The research team measured battery performance across multiple operating conditions."
    class StructuredClaimAdapter:
        def generate(self, *, prompt, model):
            return json.dumps({"claims": [sentence]})

    registry = ModelRegistry()
    registry.register(ModelSpec(
        model_id="local-model-test", provider="test",
        capabilities=("claim_extraction",), max_context_tokens=10000,
        privacy_level="internal", cost_per_1k_tokens=0.0,
        enabled=True, configured=True, adapter_key="structured-test",
    ))
    gateway = ModelGateway(registry, {"structured-test": StructuredClaimAdapter()})
    graph = KnowledgeGraph(tmp_path / "graph.sqlite")
    with KnowledgeIntegrationEngine(tmp_path / "gate6.sqlite", graph=graph, authenticator=auth) as gate6:
        with ClaimExtractionEngine(tmp_path / "gate9.sqlite", authenticator=auth) as gate9:
            ingested = gate6.ingest_text(
                title="Reviewed research", content=sentence + " Another sentence provides context.",
                provenance="human-reviewed test source", session_token=owner_session.token,
            )
            document_id = ingested["document"]["document_id"]
            gate6.mark_reviewed(document_id, session_token=owner_session.token)
            result = gate9.extract_candidates_with_model(
                gate6, document_id, domain="battery-research",
                gateway=gateway,
                request=ModelRequest(
                    "claim_extraction", estimated_input_tokens=500,
                    max_cost_per_1k_tokens=0.0, required_privacy="internal",
                ),
                session_token=owner_session.token,
            )
            assert result["created_count"] == 1
            candidate = result["candidates"][0]
            assert candidate["state"] == "PENDING_REVIEW"
            assert graph.get_node(candidate["candidate_id"]) is None
            accepted = gate9.review_candidate(
                gate6, candidate["candidate_id"], decision="accept",
                session_token=owner_session.token, scope="Battery measurements in the reviewed source",
            )
            claim_id = accepted["gate6_claim_id"]
            assert gate6.list_claims(document_id, session_token=owner_session.token, state="PENDING_REVIEW")
            gate6.approve_document(document_id, session_token=owner_session.token)
            approved = gate6.approve_claim(claim_id, session_token=owner_session.token)
            assert approved["state"] == "APPROVED"
            assert graph.get_node(claim_id)["kind"] == "claim"
    graph.close()
    auth.close()
