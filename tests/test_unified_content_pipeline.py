import json
from hashlib import sha256

import pytest

from ishan_mehra.unified_content_pipeline import UnifiedContentPipeline


SOURCE = "वसिष्ठ ने इक्ष्वाकु वंश का वर्णन किया। अज से दशरथ हुए। दशरथ से राम और लक्ष्मण उत्पन्न हुए।"
CLAIMS = [
    {"claim_id": "C-1", "document_id": "DOC-1", "statement": "अज से दशरथ हुए।", "state": "APPROVED"},
    {"claim_id": "C-2", "document_id": "DOC-1", "statement": "दशरथ से राम और लक्ष्मण उत्पन्न हुए।", "state": "APPROVED"},
]


def source_document(state="APPROVED"):
    return {
        "document_id": "DOC-1",
        "title": "वाल्मीकि रामायण, बालकाण्ड सर्ग 70",
        "content": SOURCE,
        "content_hash": sha256(SOURCE.encode("utf-8")).hexdigest(),
        "provenance": "test fixture; source edition must be independently recorded",
        "state": state,
    }


def valid_output():
    return {
        "youtube": {
            "title": "श्रीराम जी की वंशावली का एक महत्वपूर्ण सूत्र",
            "hook": "वाल्मीकि रामायण में वंशावली कैसे बताई गई है?",
            "description": "ग्रंथ-आधारित शोध प्रारूप।",
            "sections": [{
                "heading": "अज और दशरथ",
                "narration": "ग्रंथ में अज से दशरथ का संबंध बताया गया है।",
                "claim_refs": ["C-1"],
                "source_quotes": ["अज से दशरथ हुए।"],
            }],
        },
        "vishnu_ananta": {
            "module_title": "इक्ष्वाकु वंश — शोध दृश्य",
            "summary": "ग्रंथ-स्रोत से जुड़ा कथा मॉड्यूल।",
            "scenes": [{
                "scene_title": "वंशावली का पाठ",
                "narration": "वसिष्ठ वंश का वर्णन करते हैं।",
                "visual_description": "गुरुकुल में वंशावली का प्रतीकात्मक चित्रण।",
                "dialogue": ["गुरु: अब इस वंशक्रम को समझो।"],
                "claim_refs": ["C-1"],
                "source_quotes": ["वसिष्ठ ने इक्ष्वाकु वंश का वर्णन किया।"],
            }],
        },
    }


class FakeGateway:
    def __init__(self, payload=None, status="SUCCEEDED"):
        self.payload = payload if payload is not None else valid_output()
        self.status = status
        self.calls = 0

    def generate(self, *, request, prompt):
        self.calls += 1
        if self.status != "SUCCEEDED":
            return {"status": self.status, "generated": False}
        return {"status": "SUCCEEDED", "output": json.dumps(self.payload, ensure_ascii=False)}


def test_one_approved_source_generates_two_linked_unpublished_drafts():
    pipeline = UnifiedContentPipeline()
    gateway = FakeGateway()
    package = pipeline.generate(
        document=source_document(), approved_claims=CLAIMS,
        gateway=gateway, request=object(), model_id="test-local-model",
    )
    assert package["status"] == "DRAFT_UNVERIFIED"
    assert package["youtube"]["sections"][0]["claim_refs"] == ["C-1"]
    assert package["vishnu_ananta"]["scenes"][0]["claim_refs"] == ["C-1"]
    assert package["publish_allowed"] is False
    assert package["export_allowed"] is False
    assert package["vishnu_ananta"]["visualization_status"] == "ARTISTIC_RECONSTRUCTION_NOT_HISTORICAL_RECORD"
    assert pipeline.get_package(package["package_id"]) == package


def test_unapproved_document_is_blocked_before_model_call():
    pipeline = UnifiedContentPipeline()
    gateway = FakeGateway()
    with pytest.raises(ValueError, match="APPROVED"):
        pipeline.generate(
            document=source_document("REVIEWED"), approved_claims=CLAIMS,
            gateway=gateway, request=object(), model_id="test-local-model",
        )
    assert gateway.calls == 0


def test_unapproved_claim_is_blocked():
    pipeline = UnifiedContentPipeline()
    claims = [dict(CLAIMS[0], state="PENDING_REVIEW")]
    with pytest.raises(ValueError, match="APPROVED"):
        pipeline.generate(
            document=source_document(), approved_claims=claims,
            gateway=FakeGateway(), request=object(), model_id="test-local-model",
        )


def test_claim_from_different_document_is_rejected():
    pipeline = UnifiedContentPipeline()
    claims = [dict(CLAIMS[0], document_id="DOC-OTHER")]
    with pytest.raises(ValueError, match="same approved source document"):
        pipeline.generate(
            document=source_document(), approved_claims=claims,
            gateway=FakeGateway(), request=object(), model_id="test-local-model",
        )


def test_unknown_claim_reference_is_rejected():
    pipeline = UnifiedContentPipeline()
    payload = valid_output()
    payload["youtube"]["sections"][0]["claim_refs"] = ["NOT-APPROVED"]
    with pytest.raises(ValueError, match="not approved"):
        pipeline.generate(
            document=source_document(), approved_claims=CLAIMS,
            gateway=FakeGateway(payload), request=object(), model_id="test-local-model",
        )


def test_fabricated_source_quote_is_rejected():
    pipeline = UnifiedContentPipeline()
    payload = valid_output()
    payload["vishnu_ananta"]["scenes"][0]["source_quotes"] = ["यह वाक्य मूल स्रोत में नहीं है।"]
    with pytest.raises(ValueError, match="verbatim"):
        pipeline.generate(
            document=source_document(), approved_claims=CLAIMS,
            gateway=FakeGateway(payload), request=object(), model_id="test-local-model",
        )


def test_source_hash_mismatch_is_rejected():
    pipeline = UnifiedContentPipeline()
    doc = source_document()
    doc["content"] += " बदला हुआ पाठ।"
    with pytest.raises(ValueError, match="hash mismatch"):
        pipeline.generate(
            document=doc, approved_claims=CLAIMS,
            gateway=FakeGateway(), request=object(), model_id="test-local-model",
        )


def test_unavailable_model_returns_blocked_result():
    pipeline = UnifiedContentPipeline()
    result = pipeline.generate(
        document=source_document(), approved_claims=CLAIMS,
        gateway=FakeGateway(status="NO_ELIGIBLE_MODEL"),
        request=object(), model_id="not-installed",
    )
    assert result["status"] == "MODEL_UNAVAILABLE"
    assert result["generated"] is False


def test_reviews_are_append_only_and_never_enable_publishing():
    pipeline = UnifiedContentPipeline()
    package = pipeline.generate(
        document=source_document(), approved_claims=CLAIMS,
        gateway=FakeGateway(), request=object(), model_id="test-local-model",
    )
    review = pipeline.record_review(
        package["package_id"], reviewer="owner-review",
        decision="APPROVED_FOR_HUMAN_EXPORT", notes="Manual review completed.",
    )
    assert review["decision"] == "APPROVED_FOR_HUMAN_EXPORT"
    assert len(pipeline.list_reviews(package["package_id"])) == 1
    stored = pipeline.get_package(package["package_id"])
    assert stored["publish_allowed"] is False
    assert stored["export_allowed"] is False
