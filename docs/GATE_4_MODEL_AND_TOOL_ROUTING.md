# Gate 4 — Model & Tool Routing

## Purpose
Introduce a deterministic, inspectable layer that can choose an eligible model adapter and invoke only reviewed tools. Gate 4 builds on Gate 1 approval control and Gate 3 task orchestration without replacing earlier modules.

## Added files
- `src/ishan_mehra/model_registry.py`: model metadata, request constraints, deterministic router, adapter protocol and offline mock.
- `src/ishan_mehra/tool_registry.py`: explicit tool registration, input validation and Gate 1 authorization before handler invocation.
- `tests/test_model_registry.py`
- `tests/test_tool_registry.py`

## Model routing policy
A model is eligible only when it is enabled, explicitly configured, supports the requested capability, has sufficient context, meets the required privacy level, and stays within the requested cost ceiling. Eligible models are ordered deterministically: explicit preference, then lower declared cost, larger context, and model ID. Remaining eligible models form the fallback chain.

Metadata is declarative. A model marked configured is not proof that its provider is reachable, free, or operational. No provider SDK, network call, API key, or real inference endpoint is included. The mock adapter is a test double, not an AI model.

## Tool execution policy
Unknown tools are blocked. Tools must be explicitly registered with a schema and reviewed handler. Payloads are validated before authorization. Every invocation passes through Gate 1. Consequential actions require a one-use approval for the exact owner, action, and payload; emergency stop blocks execution. A handler is invoked only after authorization.

Tool metadata records network access, data access, side-effect status, and estimated cost, but these declarations do not sandbox or independently constrain handler code. Only register trusted, reviewed handlers. A handler can still perform any action its Python process is capable of.

## Security and financial boundary
The inherited Gate 1 rule remains mandatory: payments, purchases, transfers, investments, refunds, subscriptions, fees, withdrawals, external messages, public posts, contract creation, account changes, and remote deletion require explicit prior owner approval. No financial or external-service handler is bundled here. The registry authorizes; it does not prove the owner's identity. The caller must authenticate the owner before granting approval.

## Verification
Tests cover deterministic routing, privacy and cost constraints, context limits, disabled/unconfigured models, fallback order, unknown-tool blocking, schema rejection, emergency stop, exact one-use approval, and handler failure reporting.

## Not included / known limitations
- No real LLM provider adapter or model inference.
- No internet search, browser, email, payment, CRM, or business connector.
- No API-key storage, authentication, secrets management, sandbox, or mobile UI.
- No automatic provider health checks, rate-limit discovery, live pricing verification, or dynamic cost metering.
- Tool schema support is intentionally a small JSON-type subset, not full JSON Schema.
- Tool metadata is descriptive; reviewed handler code remains trusted and must be isolated before untrusted plugins are supported.
- No revenue generation is implemented or guaranteed.

## Gate 4 acceptance criteria
1. Tests pass on supported Python versions.
2. Model routing fails closed when no eligible configured adapter exists.
3. Unknown tools and invalid payloads cannot reach handlers.
4. Consequential tool handlers cannot run without exact one-use Gate 1 approval.
5. Emergency stop blocks even low-risk registered tools.
6. No secrets or paid service dependencies are committed.
