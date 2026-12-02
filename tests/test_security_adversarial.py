import pytest

from ishan_mehra.hybrid_intelligence import (
    HybridInferenceRouter, ManualChatBridge, ProviderSpec, UsageLedger,
    sanitize_remote_text,
)


@pytest.mark.parametrize("credential", [
    "token=secret123",
    "access_token=abc123",
    "refresh_token=refresh-value",
    "auth_token=auth-value",
    "password=hunter2",
    "Authorization=Bearer abcdefghijklmnop",
    "Bearer abcdefghijklmnop",
])
def test_common_credential_forms_are_redacted(credential):
    result = sanitize_remote_text("public context " + credential)
    assert result.allowed
    assert "[REDACTED_SECRET]" in result.text
    assert credential not in result.text


def test_secret_only_prompt_is_blocked_for_generic_token_key():
    result = sanitize_remote_text("token=secret123")
    assert not result.allowed
    assert result.text == ""
    assert result.reason == "SECRET_ONLY_PAYLOAD_BLOCKED"


def test_secret_never_reaches_provider_adapter():
    class CaptureAdapter:
        def __init__(self):
            self.prompt = None

        def generate(self, *, prompt, capability):
            self.prompt = prompt
            return "ok"

    adapter = CaptureAdapter()
    router = HybridInferenceRouter(
        (ProviderSpec("test", ("chat",), 1000, 10, True),),
        {"test": adapter},
        ledger=UsageLedger(),
        daily_cost_limit=0.0,
    )
    result = router.generate(
        prompt="Summarize this. token=secret123",
        capability="chat",
    )
    assert result["status"] == "SUCCEEDED"
    assert "secret123" not in adapter.prompt
    assert "[REDACTED_SECRET]" in adapter.prompt


def test_non_public_prompt_blocked_before_provider_call():
    class CaptureAdapter:
        def __init__(self):
            self.called = False

        def generate(self, *, prompt, capability):
            self.called = True
            return "should not run"

    adapter = CaptureAdapter()
    router = HybridInferenceRouter(
        (ProviderSpec("p", ("chat",), 1000, 10, True),), {"p": adapter}
    )
    result = router.generate(prompt="confidential", capability="chat", privacy="confidential")
    assert result["status"] == "BLOCKED_PRIVACY"
    assert adapter.called is False


def test_manual_bridge_blocks_secret_only_prompt():
    with pytest.raises(ValueError):
        ManualChatBridge().prepare(prompt="api_key=onlysecret")
