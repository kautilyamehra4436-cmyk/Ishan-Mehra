"""Gate 11: provider-neutral hybrid intelligence and manual session relay.

This module does not pretend ChatGPT is a callable API. It supports a safe,
auditable copy/paste bridge for the current chat and a provider adapter
contract for a future explicitly configured inference service.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import re
import sqlite3
import time
from typing import Protocol


# Match credential assignments by key name, not only provider-specific token
# prefixes. The previous expression omitted the generic "token" key, allowing
# values such as token=secret123 to pass through unchanged.
_SECRET_PATTERNS = (
    re.compile(r"(?i)\b(?:sk-[A-Za-z0-9_-]{12,}|gh[pousr]_[A-Za-z0-9_]{20,})\b"),
    re.compile(
        r"(?i)\b(?:api[_ -]?key|password|passwd|secret|access[_ -]?token|"
        r"refresh[_ -]?token|auth[_ -]?token|token|authorization)\s*[:=]\s*"
        r"(?:bearer\s+)?[^\s,;]+"
    ),
    re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._~+/-]{8,}"),
)
_PRIVATE_PATTERNS = (
    re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.I),
    re.compile(r"(?<!\d)(?:\+?\d[\d .()-]{8,}\d)(?!\d)"),
)


@dataclass(frozen=True)
class PrivacyResult:
    allowed: bool
    text: str
    redactions: int
    reason: str


def sanitize_remote_text(text: str, *, allow_personal_data: bool = False) -> PrivacyResult:
    """Redact obvious credentials and, by default, email/phone-like identifiers."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError("non-empty text required")
    cleaned = text
    count = 0
    for pattern in _SECRET_PATTERNS:
        cleaned, n = pattern.subn("[REDACTED_SECRET]", cleaned)
        count += n
    if not allow_personal_data:
        for pattern in _PRIVATE_PATTERNS:
            cleaned, n = pattern.subn("[REDACTED_PERSONAL_DATA]", cleaned)
            count += n
    # Do not send a prompt whose only useful content was a credential.
    if cleaned.strip() == "[REDACTED_SECRET]":
        return PrivacyResult(False, "", count, "SECRET_ONLY_PAYLOAD_BLOCKED")
    return PrivacyResult(True, cleaned, count, "SANITIZED_FOR_REMOTE_USE")


@dataclass(frozen=True)
class ProviderSpec:
    provider_id: str
    capabilities: tuple[str, ...]
    max_input_chars: int
    max_calls: int
    enabled: bool = False
    cost_per_call: float = 0.0

    def __post_init__(self):
        if not self.provider_id.strip() or not self.capabilities:
            raise ValueError("provider_id and capabilities required")
        if self.max_input_chars < 1 or self.max_calls < 0 or self.cost_per_call < 0:
            raise ValueError("invalid provider limits")


class InferenceAdapter(Protocol):
    def generate(self, *, prompt: str, capability: str) -> str: ...


class UsageLedger:
    """Small local quota ledger; not a billing meter or tamper-proof audit log."""
    def __init__(self, database: str = ":memory:"):
        self.db = sqlite3.connect(database)
        self.db.execute("""CREATE TABLE IF NOT EXISTS usage (
            provider_id TEXT NOT NULL, day TEXT NOT NULL, calls INTEGER NOT NULL,
            estimated_cost REAL NOT NULL, PRIMARY KEY(provider_id, day))""")
        self.db.commit()

    def used(self, provider_id: str, day: str) -> tuple[int, float]:
        row = self.db.execute(
            "SELECT calls, estimated_cost FROM usage WHERE provider_id=? AND day=?",
            (provider_id, day),
        ).fetchone()
        return (int(row[0]), float(row[1])) if row else (0, 0.0)

    def record(self, provider_id: str, day: str, cost: float) -> None:
        self.db.execute("""INSERT INTO usage(provider_id,day,calls,estimated_cost)
            VALUES(?,?,1,?) ON CONFLICT(provider_id,day) DO UPDATE SET
            calls=calls+1, estimated_cost=estimated_cost+excluded.estimated_cost""",
            (provider_id, day, cost))
        self.db.commit()


class HybridInferenceRouter:
    """Fail-closed provider routing with privacy filtering, quotas and fallback."""
    def __init__(self, providers: tuple[ProviderSpec, ...], adapters: dict[str, InferenceAdapter],
                 ledger: UsageLedger | None = None, *, daily_cost_limit: float = 0.0):
        if daily_cost_limit < 0:
            raise ValueError("daily_cost_limit cannot be negative")
        self.providers = providers
        self.adapters = dict(adapters)
        self.ledger = ledger or UsageLedger()
        self.daily_cost_limit = daily_cost_limit

    def generate(self, *, prompt: str, capability: str, privacy: str = "public",
                 allow_personal_data: bool = False, day: str | None = None) -> dict:
        if privacy != "public":
            return {"status": "BLOCKED_PRIVACY", "generated": False}
        safe = sanitize_remote_text(prompt, allow_personal_data=allow_personal_data)
        if not safe.allowed:
            return {"status": "BLOCKED_PRIVACY", "generated": False}
        today = day or time.strftime("%Y-%m-%d", time.gmtime())
        attempts = []
        for provider in self.providers:
            if not provider.enabled or capability not in provider.capabilities:
                continue
            adapter = self.adapters.get(provider.provider_id)
            if adapter is None:
                attempts.append({"provider": provider.provider_id, "status": "NO_ADAPTER"})
                continue
            if len(safe.text) > provider.max_input_chars:
                attempts.append({"provider": provider.provider_id, "status": "INPUT_LIMIT"})
                continue
            calls, cost = self.ledger.used(provider.provider_id, today)
            if calls >= provider.max_calls or cost + provider.cost_per_call > self.daily_cost_limit:
                attempts.append({"provider": provider.provider_id, "status": "QUOTA_LIMIT"})
                continue
            try:
                output = adapter.generate(prompt=safe.text, capability=capability)
                if not isinstance(output, str) or not output.strip():
                    raise ValueError("empty provider output")
                self.ledger.record(provider.provider_id, today, provider.cost_per_call)
                return {
                    "status": "SUCCEEDED", "generated": True,
                    "provider": provider.provider_id, "output": output.strip(),
                    "output_trust": "UNVERIFIED_MODEL_OUTPUT",
                    "redactions": safe.redactions,
                    "attempts": attempts + [{"provider": provider.provider_id, "status": "SUCCEEDED"}],
                }
            except Exception as exc:
                attempts.append({"provider": provider.provider_id,
                                 "status": "FAILED", "error_type": type(exc).__name__})
        return {"status": "NO_AVAILABLE_PROVIDER", "generated": False, "attempts": attempts}


@dataclass(frozen=True)
class ChatHandoff:
    handoff_id: str
    capability: str
    prompt: str
    prompt_sha256: str
    warning: str = "Paste only public, non-sensitive information into an external chat."


class ManualChatBridge:
    """Create/accept a manual handoff; never claims to call ChatGPT or verify replies."""
    def prepare(self, *, prompt: str, capability: str = "chat") -> ChatHandoff:
        safe = sanitize_remote_text(prompt)
        if not safe.allowed:
            raise ValueError("prompt blocked by privacy guard")
        digest = sha256(safe.text.encode("utf-8")).hexdigest()
        return ChatHandoff(digest[:16], capability, safe.text, digest)

    def accept_reply(self, *, handoff: ChatHandoff, reply: str) -> dict:
        if not isinstance(reply, str) or not reply.strip():
            raise ValueError("reply required")
        return {
            "status": "RECEIVED_UNVERIFIED",
            "handoff_id": handoff.handoff_id,
            "prompt_sha256": handoff.prompt_sha256,
            "reply": reply.strip(),
            "provenance": "MANUALLY_PASTED_BY_OPERATOR",
            "trusted_as_instruction": False,
            "approved_for_memory": False,
        }
