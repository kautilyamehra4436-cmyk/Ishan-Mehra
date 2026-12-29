import pytest

from ishan_mehra.hybrid_intelligence import (
    HybridInferenceRouter, ManualChatBridge, ProviderSpec, UsageLedger,
    sanitize_remote_text,
)


class FakeAdapter:
    def __init__(self, output="answer", fail=False):
        self.output, self.fail, self.prompts = output, fail, []

    def generate(self, *, prompt, capability):
        self.prompts.append(prompt)
        if self.fail:
            raise RuntimeError("offline")
        return self.output


def test_privacy_guard_redacts_secrets_and_personal_data():
    result = sanitize_remote_text("email a@b.com token=secret123")
    assert result.allowed
    assert "[REDACTED_SECRET]" in result.text
    assert "[REDACTED_PERSONAL_DATA]" in result.text
    assert "secret123" not in result.text
    assert result.redactions == 2


@pytest.mark.parametrize("credential", [
    "token=secret123", "token:secret123", "access_token=secret123",
    "api_key=secret123", 'token="secret value with spaces"',
    "password='another secret value'",
    "Authorization: Bearer eyJhbGciOiJIUzI1NiJ9.payload.signature",
])
def test_privacy_guard_redacts_common_credential_labels(credential):
    result = sanitize_remote_text(f"public text {credential} end")
    assert result.allowed
    assert "[REDACTED_SECRET]" in result.text
    assert result.redactions == 1
    assert "secret123" not in result.text
    assert "secret value" not in result.text
    assert "another secret" not in result.text
    assert "eyJhbGci" not in result.text


def test_privacy_guard_is_documented_as_heuristic_not_complete_scanner():
    assert sanitize_remote_text("public text").reason == "HEURISTIC_REDACTION_ONLY"


def test_non_public_prompt_blocked_before_provider_call():
    adapter = FakeAdapter()
    router = HybridInferenceRouter((ProviderSpec("p", ("chat",), 1000, 10, True),), {"p": adapter})
    result = router.generate(prompt="confidential", capability="chat", privacy="confidential")
    assert result["status"] == "BLOCKED_PRIVACY"
    assert adapter.prompts == []


def test_router_fails_over_and_marks_output_unverified():
    first, second = FakeAdapter(fail=True), FakeAdapter("second answer")
    providers = (ProviderSpec("first", ("chat",), 1000, 10, True),
                 ProviderSpec("second", ("chat",), 1000, 10, True))
    result = HybridInferenceRouter(providers, {"first": first, "second": second}).generate(
        prompt="public question", capability="chat")
    assert result["status"] == "SUCCEEDED"
    assert result["provider"] == "second"
    assert result["output_trust"] == "UNVERIFIED_MODEL_OUTPUT"


def test_daily_call_quota_is_enforced():
    adapter = FakeAdapter()
    router = HybridInferenceRouter((ProviderSpec("p", ("chat",), 1000, 1, True),),
                                   {"p": adapter}, ledger=UsageLedger(), daily_cost_limit=0.0)
    assert router.generate(prompt="one", capability="chat", day="2026-12-01")["generated"]
    second = router.generate(prompt="two", capability="chat", day="2026-12-01")
    assert second["status"] == "NO_AVAILABLE_PROVIDER"
    assert second["attempts"][0]["status"] == "QUOTA_LIMIT"


def test_manual_chat_bridge_is_explicitly_not_an_api():
    bridge = ManualChatBridge()
    handoff = bridge.prepare(prompt="Summarize this public topic")
    result = bridge.accept_reply(handoff=handoff, reply="A pasted answer")
    assert result["status"] == "RECEIVED_UNVERIFIED"
    assert result["trusted_as_instruction"] is False
    assert result["approved_for_memory"] is False


def test_manual_bridge_blocks_secret_only_prompt():
    with pytest.raises(ValueError):
        ManualChatBridge().prepare(prompt="api_key=onlysecret")


def test_provider_input_size_limit_fails_closed():
    adapter = FakeAdapter()
    router = HybridInferenceRouter((ProviderSpec("p", ("chat",), 3, 10, True),), {"p": adapter})
    result = router.generate(prompt="too long", capability="chat")
    assert result["status"] == "NO_AVAILABLE_PROVIDER"
    assert adapter.prompts == []
