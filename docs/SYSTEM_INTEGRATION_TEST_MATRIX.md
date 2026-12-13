# Ishan Mehra — System Integration Test Matrix (Gates 1–12)

यह दस्तावेज़ बताता है कि CI में कौन-सी जाँच वास्तव में चलती है। PASS का अर्थ automated tests पास होना है; यह production deployment या Android पर चलने का प्रमाण नहीं है।

| Gate | मुख्य मॉड्यूल | automated coverage |
|---|---|---|
| 1 | Approval & Audit Control Plane | allowlist, exact one-use approval, expiry/revocation, emergency stop, audit |
| 2 | Persistent Memory | persistence, version/revision, search, backup/restore, owner/namespace boundaries |
| 3 | Task Orchestrator | dry-run, dependencies, handler allowlist, Gate 1 approval, emergency stop |
| 4 | Model & Tool Registry | deterministic routing, mock adapter, schema validation, approval-gated tools |
| 5 | Evidence Research Engine | provenance, evidence direction, mixed/insufficient status, independence heuristic |
| 6 | Knowledge Integration | ingestion, deduplication, review/approval gates, graph integration |
| 7 | Public Source Acquisition | URL validation, redirects, type/size rules, Gate 6 handoff |
| 8 | Multi-Source Verification | source lineage, hostnames, declared groups, evidence report |
| 9 | Candidate Extraction & Matching | reviewed-source extraction, lexical matching, pending claim workflow |
| 10 | Local AI Model Integration | loopback-only Ollama protocol fixture, health/model check, chat request, redirect rejection |
| 11 | Hybrid Intelligence | privacy redaction, provider fallback, quotas, input limits, manual chat handoff provenance |
| 12 | Unified Content Pipeline | one approved source → YouTube + VISHNU ANANTA drafts, approved claim IDs, exact source quotes, append-only reviews, publishing blocked |
| 4→10 | Model routing integration | model routing and model-output isolation from financial tools |
| 7→9 | Research vertical integration | acquisition fixture → review → claim candidate → human decision → graph approval → evidence report |

## अनिवार्य संचालन नियम
1. हर नया Gate: unit tests + integration test + full repository CI matrix (Python 3.11/3.12/3.13)।
2. कोई Gate PASS तभी कहलाएगा जब सभी CI jobs सफल हों।
3. पुराने Gates के API और सुरक्षा सीमाएँ inspect होंगी।
4. पुराने files delete/overwrite नहीं होंगे, जब तक targeted bug fix आवश्यक न हो।
5. वित्तीय कार्रवाई, संदेश भेजना, सार्वजनिक पोस्ट, contract, account setting या remote deletion पर Gate 1 की explicit prior approval लागू रहेगी।
6. Mock test वास्तविक provider integration नहीं है।
7. CI success live reachability, uptime, authentication, deployment, Android compatibility या revenue generation का प्रमाण नहीं है।

## Gate 11 की अतिरिक्त जाँच
- Provider router fake adapters से failover, quota और size-limit behavior जाँचता है।
- ManualChatBridge prompt hash और manually pasted response provenance दर्ज करता है; reply unverified रहता है।
- Privacy guard credentials तथा सामान्य email/phone patterns redact करता है; यह पूर्ण DLP नहीं है।
- इस repository में ChatGPT private session को call करने वाला API नहीं है। कोई external provider key/endpoint configured नहीं है।

## Gate 12 की अतिरिक्त जाँच
- One approved source record produces two coordinated drafts from the same source hash.
- Unapproved source documents and claims are rejected before generation.
- Claim references must resolve to approved claim IDs; source quotes must match verbatim.
- Both outputs remain drafts. No YouTube upload, publishing, 3D rendering or external side effect is implemented.
- Visual scenes are labelled as artistic reconstruction, not historical recording.

## वर्तमान सिस्टम-स्तर की सीमाएँ
- Gate 10 वास्तविक Ollama weights/inference या user device installation की पुष्टि नहीं करता।
- Gate 11 live provider inference, always-on endpoint, background autonomy या revenue generation प्रमाणित नहीं करता।
- Gate 7 के DNS pre-check और subsequent connection के बीच DNS rebinding/TOCTOU risk है।
- Gate 6 reviewer label authentication नहीं है; वास्तविक owner authentication और mobile confirmation UI नहीं हैं।
- SQLite stores के लिए production encryption, cloud sync और tamper-proof backup नहीं हैं।
- Source quality, claim extraction, matching और evidence direction की मानवीय समीक्षा आवश्यक है।
