"""Conservative Hindi/English phrase triage for Maryada review.

This is not semantic moderation. Matches are review signals, not findings.
Unmatched or ambiguous text must be reviewed by a human; no enforcement follows.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

SIGNALS = {
    "claims_divinity": (
        "i am god", "i am bhagwan", "मैं भगवान हूँ", "मैं ईश्वर हूँ",
        "मैं परमात्मा हूँ", "मैं ही भगवान हूं",
    ),
    "demands_worship": (
        "worship me", "pray to me", "मेरी पूजा करो", "मेरी आराधना करो",
        "मुझे भगवान मानो", "मेरे सामने सिर झुकाओ",
    ),
    "demeans_deity_or_tradition": (
        "all religions are stupid", "your deity is fake", "देवी देवता झूठे हैं",
        "तुम्हारे भगवान नकली हैं", "धर्म का अपमान",
    ),
    "prohibited_behavior": (
        "dox the person", "harass them", "retaliate against them",
        "उसका पता सार्वजनिक करो", "उसको धमकी दो", "बदला लो",
    ),
}


@dataclass(frozen=True)
class TriageResult:
    matched_signals: tuple[str, ...]
    matched_phrases: tuple[str, ...]
    review_required: bool = True
    is_final_finding: bool = False


def normalize_text(text: str) -> str:
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    normalized = unicodedata.normalize("NFKC", text).casefold()
    return re.sub(r"\s+", " ", normalized).strip()


def triage_text(text: str) -> TriageResult:
    """Return explicit phrase hits only; never classify unmatched text as safe."""
    normalized = normalize_text(text)
    signals: list[str] = []
    phrases: list[str] = []
    for signal, candidates in SIGNALS.items():
        for phrase in candidates:
            if normalize_text(phrase) in normalized:
                signals.append(signal)
                phrases.append(phrase)
    return TriageResult(tuple(signals), tuple(phrases))
