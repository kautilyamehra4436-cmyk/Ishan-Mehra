# Gate 8 — Multi-Source Research & Cross-Verification Engine

## उद्देश्य
Gate 5 के evidence ledger के ऊपर कई स्रोतों की lineage, घोषित independence groups,
समर्थन/विरोधी साक्ष्य और cross-source summary को एक रिपोर्ट में जोड़ना।

## जो लागू हुआ
- `src/ishan_mehra/multi_source_verification.py`
- `tests/test_multi_source_verification.py`
- यह engine Gate 5 के `ResearchEngine` को reuse करता है; अलग सत्य-निर्णय प्रणाली नहीं बनाता।
- प्रत्येक स्रोत के लिए title/type, publisher/author, publication date, locator,
  manual quality rating/reason, content hash (वैकल्पिक), lineage note और
  अनिवार्य declared independence group रिकॉर्ड होता है।
- HTTP(S) locator से केवल normalized hostname निकाला जाता है। इसे publisher
  identity या स्वतंत्रता का प्रमाण नहीं माना जाता।
- एक ही declared independence group के स्रोत Gate 5 के नियम के अनुसार
  एक ही evidence contribution group में गिने जाते हैं।
- रिपोर्ट में source count, distinct hostnames, declared groups, lineage metadata,
  evidence status और interpretation caveats शामिल हैं।
- Supports, contradicts और contextualizes relations Gate 5 के माध्यम से दर्ज होते हैं।

## सुरक्षा और सत्यता सीमाएँ
- दावा, relation, rationale, quality rating और independence group मनुष्य द्वारा दिए जाते हैं।
- कोई automatic claim extraction, semantic entailment, source authentication,
  publisher ownership resolution, plagiarism detection या truth verification नहीं है।
- अलग hostnames का अर्थ स्वतंत्र स्रोत नहीं है। Syndication, shared ownership,
  common funding, copied content और derivative reporting की जाँच मनुष्य को करनी होगी।
- Evidence balance heuristic है; probability, confidence calibration या proof नहीं।
- यह module किसी payment, message, public post या अन्य external action को execute नहीं करता।
- SQLite local storage है; encryption, authenticated users, cloud sync और tamper-proof audit शामिल नहीं हैं।
- Gate 7 से प्राप्त सामग्री Gate 6 में INGESTED ही रहती है; review/approval अलग आवश्यक है।
- दो SQLite stores के बीच distributed transaction नहीं है; crash recovery/reconciliation भविष्य का कार्य है।

## मोबाइल से चलाने का छोटा उदाहरण
```python
from ishan_mehra.multi_source_verification import MultiSourceVerificationEngine

with MultiSourceVerificationEngine("data/cross.sqlite") as research:
    claim = research.add_claim(
        statement="जाँचा जाने वाला सटीक दावा",
        scope="किस समय, स्थान या समूह के लिए दावा है",
        domain="इतिहास"
    )
    source = research.add_source(
        title="स्रोत का शीर्षक",
        source_type="primary",
        quality_rating=4,
        quality_reason="प्राथमिक स्रोत; संदर्भ और प्रामाणिकता की मानवीय समीक्षा",
        independence_group="publisher-or-origin-identifier",
        locator="https://example.org/document"
    )
    research.link_evidence(
        claim_id=claim, source_id=source,
        relation="supports",
        rationale="यह स्रोत दावे के किस हिस्से को कैसे समर्थन देता है"
    )
    print(research.export_report(claim))
```

## Gate 8 PASS मानदंड
- एक दावे पर अनेक स्रोतों के समर्थन और विरोध को साथ दिखाना।
- घोषित समान origin को दोहरा evidence weight न देना।
- hostname और declared independence group को अलग-अलग दिखाना।
- अपंजीकृत स्रोत को evidence के रूप में जोड़ने से रोकना।
- बिना evidence वाले दावे को INSUFFICIENT_EVIDENCE रखना।
- Python 3.11, 3.12, 3.13 CI, compileall, pytest और CLI self-check सफल होना।
