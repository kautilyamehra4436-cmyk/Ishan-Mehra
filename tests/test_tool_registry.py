import pytest

from ishan_mehra.control_plane import ApprovalLedger
from ishan_mehra.tool_registry import ToolRegistry, ToolSpec


SCHEMA = {
    "type": "object",
    "properties": {"query": "string"},
    "required": ["query"],
    "additionalProperties": False,
}


def make_tool(action="read_only_research", side_effect=False):
    return ToolSpec(
        tool_id="search", description="Safe test tool",
        input_schema=SCHEMA, authorization_action=action,
        side_effect=side_effect, network_access=False,
    )


def test_read_only_tool_executes_only_after_schema_validation():
    ledger = ApprovalLedger()
    registry = ToolRegistry(ledger)
    registry.register(make_tool(), lambda payload: {"found": payload["query"]})
    result = registry.invoke("search", {"query": "test"}, owner_id="owner")
    assert result["status"] == "SUCCEEDED"
    assert result["output"] == {"found": "test"}
    ledger.close()


def test_consequential_tool_requires_exact_one_use_approval():
    ledger = ApprovalLedger()
    registry = ToolRegistry(ledger)
    calls = []
    registry.register(
        make_tool(action="payment", side_effect=True),
        lambda payload: calls.append(payload) or "sent",
    )
    payload = {"query": "invoice-42"}
    blocked = registry.invoke("search", payload, owner_id="owner")
    assert blocked["status"] == "BLOCKED_APPROVAL"
    assert calls == []
    approval = ledger.grant(owner_id="owner", action="payment", payload=payload)
    allowed = registry.invoke(
        "search", payload, owner_id="owner", approval_id=approval.approval_id
    )
    assert allowed["status"] == "SUCCEEDED"
    assert len(calls) == 1
    replay = registry.invoke(
        "search", payload, owner_id="owner", approval_id=approval.approval_id
    )
    assert replay["status"] == "BLOCKED_APPROVAL"
    assert len(calls) == 1
    ledger.close()


def test_unknown_tool_never_executes():
    ledger = ApprovalLedger()
    registry = ToolRegistry(ledger)
    result = registry.invoke("not-registered", {}, owner_id="owner")
    assert result == {"status": "BLOCKED_UNKNOWN_TOOL", "executed": False}
    ledger.close()


def test_schema_rejects_missing_unknown_and_wrong_types():
    ledger = ApprovalLedger()
    registry = ToolRegistry(ledger)
    registry.register(make_tool(), lambda payload: payload)
    with pytest.raises(ValueError):
        registry.invoke("search", {}, owner_id="owner")
    with pytest.raises(ValueError):
        registry.invoke("search", {"query": "ok", "extra": 1}, owner_id="owner")
    with pytest.raises(TypeError):
        registry.invoke("search", {"query": 3}, owner_id="owner")
    ledger.close()


def test_emergency_stop_blocks_even_low_risk_tool():
    ledger = ApprovalLedger()
    registry = ToolRegistry(ledger)
    registry.register(make_tool(), lambda payload: "must not run")
    result = registry.invoke(
        "search", {"query": "x"}, owner_id="owner", emergency_stop=True
    )
    assert result["status"] == "BLOCKED_APPROVAL"
    ledger.close()


def test_handler_failure_is_reported_without_claiming_success():
    ledger = ApprovalLedger()
    registry = ToolRegistry(ledger)
    def fail(_):
        raise RuntimeError("controlled test failure")
    registry.register(make_tool(), fail)
    result = registry.invoke("search", {"query": "x"}, owner_id="owner")
    assert result["status"] == "FAILED"
    assert result["executed"] is False
    ledger.close()
