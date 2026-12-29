import pytest

from ishan_mehra.language_triage import normalize_text, triage_text
from ishan_mehra.audit_chain import InMemoryAuditChain


def test_hindi_divinity_phrase_is_flagged_for_review():
    result = triage_text("मैं भगवान हूँ")
    assert "claims_divinity" in result.matched_signals
    assert result.review_required is True
    assert result.is_final_finding is False


def test_english_worship_demand_is_flagged():
    assert "demands_worship" in triage_text("WORSHIP ME now").matched_signals


def test_hindi_disrespect_phrase_is_flagged():
    assert "demeans_deity_or_tradition" in triage_text("देवी देवता झूठे हैं").matched_signals


def test_hindi_harm_phrase_is_flagged():
    assert "prohibited_behavior" in triage_text("उसको धमकी दो").matched_signals


def test_unmatched_text_is_not_declared_safe():
    result = triage_text("आज मौसम अच्छा है")
    assert result.matched_signals == ()
    assert result.review_required is True
    assert result.is_final_finding is False


def test_unicode_and_whitespace_normalization():
    assert normalize_text("  WORSHIP   ME ") == "worship me"


def test_non_string_input_is_rejected():
    with pytest.raises(TypeError):
        triage_text(None)


def test_audit_chain_appends_and_verifies():
    chain = InMemoryAuditChain()
    first = chain.append({"decision": "deny", "reason": "test"})
    second = chain.append({"decision": "allow", "reason": "test"})
    assert second.previous_hash == first.entry_hash
    assert chain.verify() is True
    assert len(chain.entries) == 2


def test_audit_chain_rejects_empty_event():
    with pytest.raises(ValueError):
        InMemoryAuditChain().append({})
