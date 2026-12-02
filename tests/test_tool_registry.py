import pytest

from ishan_mehra.control_plane import ApprovalLedger
from ishan_mehra.owner_auth import OwnerAuthenticator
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


def setup(tmp_path):
    auth = OwnerAuthenticator(tmp_path / "auth.sqlite", iterations=100_000)
    auth.register_owner("owner", "correct-horse-battery")
    session = auth.authenticate("owner", "correct-horse-battery")
    assert session is not None
    ledger = ApprovalLedger(tmp_path / "ledger.sqlite", authenticator=auth)
    return auth, session, ledger


def test_read_only_tool_executes_only_after_schema_validation(tmp_path):
    auth, session, ledger = setup(tmp_path)
    registry = ToolRegistry(ledger)
    registry.register(make_tool(), lambda payload: {"found": payload["query"]})
    result = registry.invoke("search", {"query": "test"}, session_token=session.token)
    assert result["status"] == "SUCCEEDED"
    assert result["output"] == {"found": "test"}
    ledger.close()
    auth.close()


def test_consequential_tool_requires_exact_one_use_approval(tmp_path):
    auth, session, ledger = setup(tmp_path)
    registry = ToolRegistry(ledger)
    calls = []
    registry.register(
        make_tool(action="payment", side_effect=True),
        lambda payload: calls.append(payload) or "sent",
    )
    payload = {"query": "invoice-42"}
    blocked = registry.invoke("search", payload, session_token=session.token)
    assert blocked["status"] == "BLOCKED_APPROVAL"
    assert calls == []
    approval = ledger.grant(session_token=session.token, action="payment", payload=payload)
    allowed = registry.invoke(
        "search", payload, session_token=session.token, approval_id=approval.approval_id
    )
    assert allowed["status"] == "SUCCEEDED"
    assert len(calls) == 1
    replay = registry.invoke(
        "search", payload, session_token=session.token, approval_id=approval.approval_id
    )
    assert replay["status"] == "BLOCKED_APPROVAL"
    assert len(calls) == 1
    ledger.close()
    auth.close()


def test_unknown_tool_never_executes(tmp_path):
    auth, session, ledger = setup(tmp_path)
    registry = ToolRegistry(ledger)
    result = registry.invoke("not-registered", {}, session_token=session.token)
    assert result == {"status": "BLOCKED_UNKNOWN_TOOL", "executed": False}
    ledger.close()
    auth.close()


def test_schema_rejects_missing_unknown_and_wrong_types(tmp_path):
    auth, session, ledger = setup(tmp_path)
    registry = ToolRegistry(ledger)
    registry.register(make_tool(), lambda payload: payload)
    with pytest.raises(ValueError):
        registry.invoke("search", {}, session_token=session.token)
    with pytest.raises(ValueError):
        registry.invoke("search", {"query": "ok", "extra": 1}, session_token=session.token)
    with pytest.raises(TypeError):
        registry.invoke("search", {"query": 3}, session_token=session.token)
    ledger.close()
    auth.close()


def test_emergency_stop_blocks_even_low_risk_tool(tmp_path):
    auth, session, ledger = setup(tmp_path)
    registry = ToolRegistry(ledger)
    registry.register(make_tool(), lambda payload: "must not run")
    result = registry.invoke(
        "search", {"query": "x"}, session_token=session.token, emergency_stop=True
    )
    assert result["status"] == "BLOCKED_APPROVAL"
    ledger.close()
    auth.close()


def test_handler_failure_is_reported_without_claiming_success(tmp_path):
    auth, session, ledger = setup(tmp_path)
    registry = ToolRegistry(ledger)
    def fail(_):
        raise RuntimeError("controlled test failure")
    registry.register(make_tool(), fail)
    result = registry.invoke("search", {"query": "x"}, session_token=session.token)
    assert result["status"] == "FAILED"
    assert result["executed"] is True
    assert result["outcome_uncertain"] is True
    ledger.close()
    auth.close()


def test_side_effect_tool_cannot_use_low_risk_action():
    with pytest.raises(ValueError, match="consequential action"):
        ToolSpec(
            tool_id="unsafe", description="Unsafe test tool",
            input_schema=SCHEMA, authorization_action="read_only_research",
            side_effect=True,
        )


def test_forged_session_never_reaches_handler(tmp_path):
    auth, session, ledger = setup(tmp_path)
    registry = ToolRegistry(ledger)
    calls = []
    registry.register(make_tool(), lambda payload: calls.append(payload))
    result = registry.invoke("search", {"query": "x"}, session_token="forged")
    assert result["status"] == "BLOCKED_AUTHENTICATION"
    assert calls == []
    ledger.close()
    auth.close()
