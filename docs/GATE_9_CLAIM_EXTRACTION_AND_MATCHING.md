# Gate 9 — Candidate Claim Extraction & Evidence Passage Matching

## उद्देश्य
Gate 6 में समीक्षा किए गए स्रोत-पाठ से संभावित दावा-वाक्य निकालना और अन्य समीक्षा किए गए दस्तावेज़ों में उनसे शब्द-आधारित समानता रखने वाले अंश ढूँढ़ना।

## लागू फाइलें
- `src/ishan_mehra/claim_extraction.py`
- `tests/test_claim_extraction.py`
- यह दस्तावेज़

## वास्तविक क्षमता
- केवल Gate 6 के REVIEWED/APPROVED दस्तावेज़ों से sentence-shaped candidates बनते हैं।
- उम्मीदवार दावे `PENDING_REVIEW` रहते हैं।
- अन्य REVIEWED/APPROVED दस्तावेज़ों के chunks पर token Jaccard overlap से ranked passage suggestions मिलते हैं।
- मैच में दस्तावेज़, chunk, offsets, साझा शब्द, score और विधि दर्ज होती है।
- मानव reviewer candidate स्वीकार/अस्वीकार कर सकता है।
- स्वीकार करने पर Gate 6 में नया claim केवल `PENDING_REVIEW` के रूप में बनता है; Gate 6 की अलग document approval और claim approval प्रक्रिया आवश्यक है।
- अस्वीकृत candidate Gate 6 या KnowledgeGraph में नहीं जाता।

## क्या अभी नहीं है
- यह LLM नहीं है। कोई AI model invoke नहीं होता।
- Sentence splitting और matching deterministic heuristic हैं; भाषा-विशेष समझ, समानार्थक शब्द, negation, समय/स्थान/मात्रा की समानता या causal relation नहीं समझते।
- Token overlap relevance का संकेत है, समर्थन/विरोध का निर्णय नहीं।
- स्रोत की सत्यता, स्वतंत्रता या लेखक की पहचान प्रमाणित नहीं होती।
- Gate 8 में evidence relation जोड़ने से पहले मनुष्य को passage पढ़कर relation और rationale तय करना होगा।
- PDFs/OCR, multilingual embeddings, vector database, model provider API, browser automation और mobile UI शामिल नहीं हैं।
- Gate 6 reviewer field अभी authentication नहीं है; production में वास्तविक owner authentication चाहिए।

## AI मॉडल से वैकल्पिक निष्कर्षण
Gate 10 के configured `ModelGateway` को देकर `extract_candidates_with_model` चलाया जा सकता है। मॉडल से केवल मूल reviewed दस्तावेज़ के अक्षरशः मौजूद वाक्य स्वीकार किए जाते हैं। यह तरीका भी candidate को `PENDING_REVIEW` में ही रखता है; human review और Gate 6 approval अनिवार्य हैं। मॉडल उपलब्ध न हो तो deterministic extraction चलता रहेगा।

## न्यूनतम उपयोग
```python
from ishan_mehra.knowledge_integration import KnowledgeIntegrationEngine
from ishan_mehra.claim_extraction import ClaimExtractionEngine

with KnowledgeIntegrationEngine("data/gate6.sqlite") as gate6:
    with ClaimExtractionEngine("data/gate9.sqlite") as gate9:
        # पहले दस्तावेज़ को REVIEWED कराएँ
        candidates = gate9.extract_candidates(
            gate6, "DOCUMENT_ID", domain="research-domain"
        )
        for candidate in candidates:
            matches = gate9.match_passages(
                gate6, candidate["candidate_id"], top_k=5
            )
            print(candidate["statement"], matches)
        # मानव जाँच के बाद ही:
        # gate9.review_candidate(..., decision="accept", reviewer="owner", scope="...")
        # फिर Gate 6 में document और claim approval अलग से करें।
```

## Gate 9 PASS मानदंड
- Unreviewed document से extraction रोकना।
- दूसरे unreviewed document को matching evidence candidate न बनाना।
- self-match रोकना।
- deterministic ranked passage matches और offsets लौटाना।
- accept पर Gate 6 में केवल PENDING_REVIEW claim बनाना।
- reject पर Gate 6 claim/graph write न होना।
- Python 3.11/3.12/3.13 CI, compileall, pytest और CLI self-check PASS।
- End-to-end pipeline test: Gate 6 ingestion → review → Gate 9 extraction/matching → human decision → Gate 6 approval → KnowledgeGraph node.
