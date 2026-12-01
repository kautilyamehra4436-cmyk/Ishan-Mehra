# Ishan Mehra

**PRIMORDIAL** is the research and design philosophy. **Ishan Mehra** is the project and system name.

An evidence-first, modular AI research and engineering framework.

## Start here
1. Read [the Master Blueprint](docs/MASTER_BLUEPRINT.md).
2. Read [the repository file report](FILE_REPORT.md).
3. Read [the project report](PROJECT_REPORT.md).
4. Read [Gate 11 — Hybrid Intelligence](docs/GATE_11_HYBRID_INTELLIGENCE.md).

## Python 3.11+
```bash
python -m pip install -e ".[dev]"
pytest -q
python -m ishan_mehra.system_quality
python -m ishan_mehra "Run Ishan Mehra self-check"
```

## Implemented architecture
- Gates 1–3: approval/audit, persistent memory, task orchestration.
- Gates 4–6: model/tool routing, evidence research, review-gated knowledge integration.
- Gates 7–9: safe public-source acquisition, cross-verification, claim extraction.
- Gate 10: loopback-only Ollama adapter.
- Gate 11: provider-neutral hybrid routing, privacy guard, quota ledger and manual ChatGPT handoff.

## Important boundary
This repository is not a trained LLM and does not host an always-on inference service. Gate 11's manual bridge does not call ChatGPT's private runtime; provider routing requires a separately configured real adapter. Mock tests are not live inference. No Android app/device test, background autonomy or revenue generation is claimed.
