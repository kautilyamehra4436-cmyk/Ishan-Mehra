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
6. Read [Legendary Security Audit Matrix](docs/LEGENDARY_SECURITY_AUDIT_MATRIX.md).
7. Read [Security First Remediation](docs/SECURITY_FIRST_REMEDIATION.md).
8. Read [Gate 11 — Hybrid Intelligence](docs/GATE_11_HYBRID_INTELLIGENCE.md).

## Security automation
- [CodeQL Python security analysis](.github/workflows/codeql.yml) runs on security-branch pushes, pull requests to main, weekly and manually.
- [Dependabot configuration](.github/dependabot.yml) checks Python dependencies and GitHub Actions weekly.

## Python 3.11+
~~~bash
python -m pip install -e ".[dev]"
pytest -q
python -m ishan_mehra.system_quality
python -m ishan_mehra "Run Ishan Mehra self-check"
~~~

## Implemented architecture
- Gate 1: local owner authentication primitive, session-bound approval ledger, authenticated tool/task boundaries and per-owner tamper-evident audit chain.
- Gate 2: authenticated persistent memory with owner-matched session checks.
- Gate 5: authenticated owner-bound research ledger and evidence records.
- Gate 6: authenticated, single-owner knowledge database and review decisions.
- Gate 7: public-source acquisition with authenticated Gate 6 ingestion handoff.
- Gate 8: authenticated owner-bound multi-source verification.
- Gate 9: owner-bound claim candidates, source matching and authenticated review.
- Gate 10: loopback-only Ollama adapter.
- Gate 11: provider-neutral hybrid routing, privacy guard, quota ledger and manual ChatGPT handoff.

## Important boundary
This repository is not a trained LLM and does not host an always-on inference service. Gate 11's manual bridge does not call ChatGPT's private runtime; provider routing requires a separately configured real adapter. Mock tests are not live inference. Owner authentication is a local primitive, not yet connected to a production login UI or hardened remote identity boundary. SQLite files are not encrypted at rest. No Android app/device test, background autonomy, live revenue generation or production-grade uptime is claimed.
