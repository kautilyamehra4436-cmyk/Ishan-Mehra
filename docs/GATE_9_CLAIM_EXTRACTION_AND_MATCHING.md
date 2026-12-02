# Gate 9 — Authenticated Candidate Claim Extraction & Evidence Passage Matching

## Purpose
Gate 6 में owner-reviewed स्रोत-पाठ से संभावित दावा-वाक्य निकालना और अन्य owner-reviewed दस्तावेज़ों में उनसे शब्द-आधारित समानता रखने वाले अंश ढूँढ़ना।

## वास्तविक क्षमता
- ClaimExtractionEngine एक configured OwnerAuthenticator माँगता है।
- Candidate database पहले authenticated owner से bind होता है; दूसरे owner और forged/expired session को deny किया जाता है।
- Candidate create/read/list/match/review operations live session के बिना उपलब्ध नहीं हैं।
- केवल Gate 6 के REVIEWED/APPROVED दस्तावेज़ों से sentence-shaped candidates बनते हैं।
- उम्मीदवार दावे **PENDING_REVIEW** रहते हैं।
- दूसरे REVIEWED/APPROVED दस्तावेज़ों के chunks पर token Jaccard overlap से ranked passage suggestions मिलते हैं।
- Accept करने पर Gate 6 में नया claim केवल **PENDING_REVIEW** बनता है; Gate 6 की अलग document और claim approval प्रक्रिया आवश्यक है।
- Reject करने पर Gate 6 claim या KnowledgeGraph write नहीं होता।

## AI मॉडल से वैकल्पिक निष्कर्षण
extract_candidates_with_model model gateway को source text देता है। Prompt में source को स्पष्ट रूप से untrusted data चिह्नित किया जाता है। मॉडल से केवल मूल source में अक्षरशः मौजूद वाक्य स्वीकार किए जाते हैं। मॉडल output candidate को स्वतः approve नहीं करता। Prompt-injection adversarial test इस व्यवहार को जाँचता है।

## क्या अभी नहीं है
- यह semantic fact checker नहीं है। Token overlap support/contradiction का निर्णय नहीं करता।
- स्रोत की सत्यता, स्वतंत्रता या publisher identity प्रमाणित नहीं होती।
- PDFs/OCR, multilingual embeddings, vector database, browser automation और mobile UI शामिल नहीं हैं।
- ClaimExtractionEngine database अभी local SQLite है; encryption at rest और host ACLs अलग से लागू करने होंगे।
- Model output और retrieved source text untrusted data हैं; वे system policy या owner approval को override नहीं कर सकते।

## उपयोग
~~~python
from ishan_mehra.owner_auth import OwnerAuthenticator
from ishan_mehra.knowledge_integration import KnowledgeIntegrationEngine
from ishan_mehra.claim_extraction import ClaimExtractionEngine

auth = OwnerAuthenticator("data/owner-auth.sqlite3")
session = auth.authenticate("owner-1", password_from_secure_local_prompt)
if session is None:
    raise PermissionError("owner authentication failed")

with KnowledgeIntegrationEngine("data/gate6.sqlite", authenticator=auth) as gate6:
    with ClaimExtractionEngine("data/gate9.sqlite", authenticator=auth) as gate9:
        candidates = gate9.extract_candidates(
            gate6, "DOCUMENT_ID", domain="research-domain",
            session_token=session.token,
        )
        for candidate in candidates:
            matches = gate9.match_passages(
                gate6, candidate["candidate_id"],
                session_token=session.token, top_k=5,
            )
            print(candidate["statement"], matches)
        # Human decision still requires the same live session:
        # gate9.review_candidate(..., decision="accept",
        #     session_token=session.token, scope="...")
auth.close()
~~~

## Gate 9 PASS मानदंड
- Unreviewed document से extraction रोकना।
- Unreviewed source को matching evidence candidate न बनाना।
- Self-match रोकना।
- Deterministic ranked passage matches और offsets लौटाना।
- Accept पर Gate 6 में केवल PENDING_REVIEW claim बनाना।
- Reject पर Gate 6 claim/graph write न होना।
- Forged session और cross-owner candidate database access रोकना।
- Prompt-injection source text untrusted data के रूप में रखना।
- Python 3.11/3.12/3.13 CI, compileall, pytest और CLI self-check PASS।
