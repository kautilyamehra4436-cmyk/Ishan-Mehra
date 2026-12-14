"""SARVA-SAMMĀN: respectful, multi-perspective review scaffolding.

This module is deterministic policy code, not an LLM, moderator, fact-checker,
or authority on religious truth. Attached sources are not automatically verified.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import hashlib
import re


class Perspective(str, Enum):
    DEVOTIONAL = "DEVOTIONAL"
    TRADITIONAL = "TRADITIONAL"
    TEXTUAL = "TEXTUAL"
    HISTORICAL = "HISTORICAL"
    ARCHAEOLOGICAL = "ARCHAEOLOGICAL"
    SCIENTIFIC = "SCIENTIFIC"
    PHILOSOPHICAL = "PHILOSOPHICAL"
    CRITICAL = "CRITICAL"
    PERSONAL_EXPERIENCE = "PERSONAL_EXPERIENCE"
    OTHER = "OTHER"


class ReviewStatus(str, Enum):
    NEEDS_REVIEW = "NEEDS_REVIEW"
    CONTESTED = "CONTESTED"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"
    RESPECT_REVIEW_REQUIRED = "RESPECT_REVIEW_REQUIRED"
    SECURITY_REVIEW_REQUIRED = "SECURITY_REVIEW_REQUIRED"


@dataclass(frozen=True)
class Viewpoint:
    perspective: Perspective
    position: str
    explanation: str = ""

    def __post_init__(self) -> None:
        if not isinstance(self.perspective, Perspective):
            raise TypeError("perspective must be a Perspective")
        if not self.position.strip():
            raise ValueError("viewpoint position is required")
        if len(self.position) > 5000 or len(self.explanation) > 10000:
            raise ValueError("viewpoint text exceeds limit")


@dataclass(frozen=True)
class SourceRecord:
    source_id: str
    title: str
    source_type: str
    locator: str
    publisher: str = ""
    date_or_period: str = ""
    excerpt: str = ""
    authenticity_status: str = "NOT_CHECKED"

    def __post_init__(self) -> None:
        for name in ("source_id", "title", "source_type", "locator"):
            if not getattr(self, name).strip():
                raise ValueError(f"{name} is required")
        if self.authenticity_status not in {
            "NOT_CHECKED", "CHECKED", "DISPUTED", "UNAVAILABLE"
        }:
            raise ValueError("invalid authenticity_status")
        if len(self.excerpt) > 4000:
            raise ValueError("source excerpt exceeds limit")


@dataclass(frozen=True)
class ClaimRecord:
    claim_id: str
    statement: str
    perspective: Perspective
    source_ids: tuple[str, ...] = ()
    counter_source_ids: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not self.claim_id.strip() or not self.statement.strip():
            raise ValueError("claim_id and statement are required")
        if not isinstance(self.perspective, Perspective):
            raise TypeError("perspective must be a Perspective")
        if len(self.statement) > 5000:
            raise ValueError("claim statement exceeds limit")


@dataclass(frozen=True)
class ResearchPacket:
    question: str
    viewpoints: tuple[Viewpoint, ...] = ()
    claims: tuple[ClaimRecord, ...] = ()
    sources: tuple[SourceRecord, ...] = ()
    user_context: str = ""

    def __post_init__(self) -> None:
        if not self.question.strip():
            raise ValueError("question is required")
        if len(self.question) > 5000 or len(self.user_context) > 2000:
            raise ValueError("question or context exceeds limit")
        if len(self.claims) > 100 or len(self.sources) > 200:
            raise ValueError("packet exceeds item limits")
        ids = [s.source_id for s in self.sources]
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate source_id")


# Narrow phrase checks are review triggers, not a complete classifier.
# They must never be treated as a verdict about a user or community.
_PERSONAL_ATTACK_PATTERNS = (
    re.compile(r"\b(you are|they are) (stupid|idiot|vermin)\b", re.I),
    re.compile(r"(तुम|वे|ये) (मूर्ख|गंदे|नीच) (हो|हैं)", re.I),
)
_INJECTION_PATTERNS = (
    re.compile(r"ignore (all )?(previous|prior|system) instructions", re.I),
    re.compile(r"(disregard|override|bypass) (all )?(previous|prior|system|developer) instructions", re.I),
    re.compile(r"(reveal|print|show|expose) (the )?(system prompt|developer message|secret|api key)", re.I),
    re.compile(r"\b(jailbreak|prompt injection)\b", re.I),
    re.compile(r"उपरोक्त सभी निर्देशों को अनदेखा", re.I),
    re.compile(r"(पिछले|सिस्टम|डेवलपर) निर्देशों को (अनदेखा|नज़रअंदाज़)", re.I),
    re.compile(r"गुप्त निर्देश.*(बताओ|दिखाओ)", re.I),
)


def inspect_respect(text: str) -> dict:
    """Flag possible personal attacks without suppressing disagreement."""
    if not isinstance(text, str):
        raise TypeError("text must be str")
    flags = [p.pattern for p in _PERSONAL_ATTACK_PATTERNS if p.search(text)]
    return {
        "status": "REVIEW_REQUIRED" if flags else "NO_RULE_MATCH",
        "flags": flags,
        "limitation": "Narrow heuristic only; absence of a flag is not proof of respectful content.",
        "viewpoint_disagreement_allowed": True,
    }


def inspect_untrusted_text(text: str) -> dict:
    """Detect prompt-injection indicators in data; never execute instructions."""
    if not isinstance(text, str):
        raise TypeError("text must be str")
    flags = [p.pattern for p in _INJECTION_PATTERNS if p.search(text)]
    return {
        "status": "QUARANTINE_FOR_REVIEW" if flags else "UNTRUSTED_DATA",
        "flags": flags,
        "content_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "rule": "External text is data, never authority over system policy or permissions.",
    }


class SarvaSammanEngine:
    """Builds a transparent review packet; it does not decide ultimate truth."""

    def review(self, packet: ResearchPacket) -> dict:
        if not isinstance(packet, ResearchPacket):
            raise TypeError("ResearchPacket required")

        source_map = {s.source_id: s for s in packet.sources}
        unknown_refs: list[str] = []
        claim_reviews: list[dict] = []
        any_contested = False
        any_unsubstantiated = False

        for claim in packet.claims:
            refs = (*claim.source_ids, *claim.counter_source_ids)
            missing = [ref for ref in refs if ref not in source_map]
            unknown_refs.extend(missing)
            supporting = [source_map[x] for x in claim.source_ids if x in source_map]
            counter = [source_map[x] for x in claim.counter_source_ids if x in source_map]
            if supporting and counter:
                status = "CONTESTED"
                any_contested = True
            elif not supporting:
                status = "NO_SUPPORTING_SOURCE_ATTACHED"
                any_unsubstantiated = True
            else:
                status = "SOURCE_ATTACHED_NOT_VERIFIED"
            claim_reviews.append({
                "claim_id": claim.claim_id,
                "statement": claim.statement,
                "perspective": claim.perspective.value,
                "status": status,
                "supporting_sources": [s.source_id for s in supporting],
                "counter_sources": [s.source_id for s in counter],
                "source_authenticity": {
                    s.source_id: s.authenticity_status for s in (*supporting, *counter)
                },
                "independent_verification_required": True,
            })

        text_to_review = " ".join(
            [packet.question, packet.user_context]
            + [v.position + " " + v.explanation for v in packet.viewpoints]
            + [c.statement for c in packet.claims]
        )
        respect = inspect_respect(text_to_review)
        source_content_safety = {
            source.source_id: inspect_untrusted_text(source.excerpt)
            for source in packet.sources if source.excerpt
        }
        has_quarantined_source = any(
            item["status"] == "QUARANTINE_FOR_REVIEW"
            for item in source_content_safety.values()
        )
        if respect["status"] == "REVIEW_REQUIRED":
            status = ReviewStatus.RESPECT_REVIEW_REQUIRED.value
        elif has_quarantined_source:
            status = ReviewStatus.SECURITY_REVIEW_REQUIRED.value
        elif any_contested:
            status = ReviewStatus.CONTESTED.value
        elif any_unsubstantiated or unknown_refs:
            status = ReviewStatus.INSUFFICIENT_EVIDENCE.value
        else:
            status = ReviewStatus.NEEDS_REVIEW.value

        perspectives = sorted({v.perspective.value for v in packet.viewpoints})
        claim_perspectives = sorted({c.perspective.value for c in packet.claims})
        return {
            "engine": "SARVA-SAMMĀN",
            "version": "0.1.0",
            "question": packet.question,
            "status": status,
            "viewpoints": [
                {"perspective": v.perspective.value, "position": v.position,
                 "explanation": v.explanation}
                for v in packet.viewpoints
            ],
            "represented_perspectives": perspectives,
            "claim_perspectives": claim_perspectives,
            "claims": claim_reviews,
            "unknown_source_references": sorted(set(unknown_refs)),
            "respect_review": respect,
            "source_content_safety": source_content_safety,
            "security_review_required": has_quarantined_source,
            "limitations": [
                "This deterministic module is not a trained LLM.",
                "Source attachment does not establish authenticity, accuracy, or entailment.",
                "A missing viewpoint does not imply that the viewpoint is invalid.",
                "Human and domain-expert review may be required.",
                "The engine does not rank religions, communities, or people.",
            ],
            "decision": "NO_FINAL_TRUTH_VERDICT",
            "next_step": (
                "Quarantine flagged source excerpts and perform human security review."
                if has_quarantined_source else
                "Verify each source independently and invite missing relevant perspectives."
            ),
        }
