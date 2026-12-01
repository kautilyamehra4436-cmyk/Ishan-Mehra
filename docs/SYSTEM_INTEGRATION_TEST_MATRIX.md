# Ishan Mehra — System Integration Test Matrix (Gates 1–9)

यह दस्तावेज़ बताता है कि CI में कौन-सी जाँच वास्तव में चलती है और उसका अर्थ क्या है।
PASS का अर्थ संबंधित automated tests पास होना है; यह production deployment या Android पर
चलने का प्रमाण नहीं है।

| Gate | मुख्य मॉड्यूल | मौजूदा automated coverage |
|---|---|---|
| 1 | Approval & Audit Control Plane | `tests/test_control_plane.py`: allowlist, exact one-use approval, expiry/revocation, emergency stop, audit |
| 2 | Persistent Memory | `tests/test_persistent_memory.py`: persistence, version/revision, search, backup/restore, owner/namespace boundaries |
| 3 | Task Orchestrator | `tests/test_task_orchestrator.py`: dry-run, dependencies, handler allowlist, Gate 1 approval, emergency stop |
| 4 | Model & Tool Registry | `tests/test_model_registry.py`, `tests/test_tool_registry.py`: deterministic routing, mock adapter, schema validation, approval-gated tools |
| 5 | Evidence Research Engine | `tests/test_research_engine.py`: provenance, evidence direction, mixed/insufficient status, independence-group heuristic |
| 6 | Knowledge Integration | `tests/test_knowledge_integration.py`: ingestion, deduplication, review/approval gates, graph integration |
| 7 | Public Source Acquisition | `tests/test_public_source_acquirer.py`: HTTP fixture responses, URL validation, redirects, type/size rules, Gate 6 handoff |
| 8 | Multi-Source Verification | `tests/test_multi_source_verification.py`: source lineage, hostnames, declared groups, evidence report |
| 9 | Candidate Extraction & Matching | `tests/test_claim_extraction.py`: reviewed-source extraction, lexical matching, pending claim workflow |
| 10 | Local AI Model Integration | `tests/test_ollama_adapter.py`: loopback-only HTTP, health/model check, chat protocol, routing, redirect rejection |
| 4→10 | Model routing integration | `tests/test_model_pipeline_e2e.py`: policy-constrained model routing and model-output isolation from financial tools |
| 7→9 | Research vertical integration | `tests/test_research_pipeline_e2e.py`: acquisition fixture → Gate 6 review → Gate 9 candidate/match → human decision → Gate 6 graph approval → Gate 8 evidence report |

## अनिवार्य संचालन नियम
1. हर नया Gate: unit tests + integration test + full repository CI matrix (Python 3.11/3.12/3.13)।
2. कोई Gate PASS तभी कहलाएगा जब सभी CI jobs सफल हों; running या partial job को PASS नहीं कहेंगे।
3. नए Gate से पहले पुराने Gate के API और सुरक्षा सीमाएँ दोबारा inspect होंगी।
4. पुराने files delete/overwrite नहीं होंगे, जब तक स्पष्ट bug fix के लिए मौजूदा file update आवश्यक न हो।
5. वित्तीय कार्रवाई, संदेश भेजना, सार्वजनिक पोस्ट, contract, account setting या remote deletion पर Gate 1 की explicit prior approval लागू रहेगी।
6. मॉडल/बाहरी सेवा का mock test वास्तविक provider integration नहीं माना जाएगा।
7. CI success को real internet reachability, mobile compatibility, uptime, authentication, deployment या revenue generation का प्रमाण नहीं माना जाएगा।

## Gate 10 की अतिरिक्त जाँच
- `python -m ishan_mehra.system_quality` हर CI matrix job में चलकर Gate 1–10 के source/test/docs और module imports की जाँच करता है।
- Ollama HTTP tests local fake server से चलते हैं; वास्तविक model weights/inference की पुष्टि उपयोगकर्ता के कंप्यूटर पर अलग से करनी होगी।
- Ollama adapter केवल loopback IP literal पर HTTP स्वीकार करता है; redirects और environment proxies बंद हैं।

## वर्तमान सिस्टम-स्तर की सीमाएँ
- Gate 10 में वास्तविक local Ollama adapter code जुड़ा है, लेकिन इस CI/chat session में उपयोगकर्ता के डिवाइस पर Ollama/model installed होने की पुष्टि नहीं है। MockModelAdapter केवल परीक्षण fixture है।
- Gate 7 के HTTP integration tests fake transport का उपयोग करते हैं; CI में वास्तविक external websites पर live fetch test नहीं होता।
- Gate 7 का DNS pre-check और subsequent connection के बीच DNS rebinding/TOCTOU risk बचा हुआ है।
- Gate 6 reviewer label authentication नहीं है; वास्तविक owner authentication और mobile confirmation UI नहीं हैं।
- Gate 2 memory तथा अन्य SQLite stores के लिए production encryption, cloud sync और hardened backup नहीं हैं।
- Gate 8/9 में source quality, claim extraction, matching और evidence direction की निर्णायक मानवीय समीक्षा आवश्यक है।
- कोई Android app/service deployment, background agent, live revenue workflow या production autonomous operation अभी प्रमाणित नहीं है।
