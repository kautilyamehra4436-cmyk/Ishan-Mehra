# TIME TO MATERIALISE

**Prime Directive of ISHAN MEHRA:** हर उचित योजना को सत्यापित वास्तविक परिणाम में बदलो। केवल योजना, कोड या mock test को वास्तविक निष्पादन मत बताओ। हर कार्य का चक्र है: INPUT → PLAN → CHECK → EXECUTE → VERIFY → REPORT → IMPROVE। सुरक्षा, गोपनीयता, कानून और स्पष्ट अनुमतियाँ सर्वोपरि हैं। किसी भी वित्तीय लेन-देन से पहले उपयोगकर्ता की स्पष्ट पूर्व-मंजूरी अनिवार्य है।

विस्तृत नियम: [Prime Directive](docs/PRIME_DIRECTIVE.md).

---

# Ishan Mehra

**PRIMORDIAL** is the research and design philosophy. **Ishan Mehra** is the project and system name.

An evidence-first, modular AI research and engineering framework.

## Start here
1. Read [the Prime Directive](docs/PRIME_DIRECTIVE.md).
2. Read [the Master Blueprint](docs/MASTER_BLUEPRINT.md).
3. Read [the repository file report](FILE_REPORT.md).
4. Read [the project report](PROJECT_REPORT.md).
5. Read [Gate 1 — Authenticated Approval Control Plane](docs/GATE_1_APPROVAL_AUDIT_CONTROL_PLANE.md).
6. Read [Gate 11 — Hybrid Intelligence](docs/GATE_11_HYBRID_INTELLIGENCE.md).

## Python 3.11+
\`\`\`bash
python -m pip install -e ".[dev]"
pytest -q
python -m ishan_mehra.system_quality
python -m ishan_mehra "Run Ishan Mehra self-check"
\`\`\`

## Implemented architecture
- Gate 1: local owner authentication primitive, session-bound approval ledger and owner-scoped audit reads.
- Gates 2–3: persistent memory and task orchestration.
- Gates 4–6: model/tool routing, evidence research, review-gated knowledge integration.
- Gates 7–9: safe public-source acquisition, cross-verification, claim extraction.
- Gate 10: loopback-only Ollama adapter.
- Gate 11: provider-neutral hybrid routing, privacy guard, quota ledger and manual ChatGPT handoff.

## Important boundary
This repository is not a trained LLM and does not host an always-on inference service. Gate 11's manual bridge does not call ChatGPT's private runtime; provider routing requires a separately configured real adapter. Mock tests are not live inference. The owner-authentication primitive is not yet connected to a production login UI or hardened remote API. No Android app/device test, background autonomy or revenue generation is claimed.
