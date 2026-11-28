# Ishan Mehra — File Report and Sequence

Repository: https://github.com/kautilyamehra4436-cmyk/Ishan-Mehra  
Default branch: main  
Project version: 0.2.0  
Package: ishan-mehra  
Python: 3.11+

## Repository file sequence

| Sequence | Path | Purpose |
|---:|---|---|
| 01 | README.md | Project identity, installation and entry point |
| 02 | pyproject.toml | Package metadata, Python requirement and test configuration |
| 03 | src/ishan_mehra/__init__.py | Public package exports |
| 04 | src/ishan_mehra/core.py | Task/evidence contracts, RITA and core pipeline |
| 05 | src/ishan_mehra/memory.py | SQLite memory categories and provenance |
| 06 | src/ishan_mehra/research.py | Falsifiable research plan builder |
| 07 | src/ishan_mehra/safety.py | Deny-by-default action authorization |
| 08 | src/ishan_mehra/cli.py | Command-line smoke test |
| 09 | src/ishan_mehra/knowledge.py | Provenance-aware SQLite knowledge graph |
| 10 | src/ishan_mehra/experiments.py | Experiment specification and descriptive evaluation |
| 11 | tests/test_core.py | Core regression tests |
| 12 | tests/test_knowledge.py | Knowledge graph and experiment tests |
| 13 | docs/MASTER_BLUEPRINT.md | Full project architecture |
| 14 | docs/SANATAN_SOURCE_MATRIX.md | Textual sources, interpretations and limits |
| 15 | docs/DEVELOPMENT_ROADMAP.md | Release gates and development sequence |
| 16 | docs/GATE_2_KNOWLEDGE_AND_EXPERIMENTS.md | Gate 2 implementation and limits |
| 17 | PROJECT_REPORT.md | Inspection, implementation and validation report |
| 18 | .github/workflows/tests.yml | Python 3.11/3.12/3.13 CI workflow |
| 19 | FILE_REPORT.md | This file sequence and status report |

## Existing ANANTA repository inspection
A separate repository, ANANTA, was inspected as reference material. Its existing files and tests are not part of this project. No claim is made that ANANTA's test results apply to Ishan Mehra.

## Gate 2 implementation
Added a local SQLite knowledge graph for source, claim, interpretation, experiment, result and counter-evidence records. Edges are typed and foreign-key constrained. Added an experiment specification requiring hypothesis, null hypothesis, baseline, control, metric, threshold and dataset provenance. Numeric comparison is explicitly descriptive, not a causal inference.

## Test status
A local isolated test harness mirroring the current core and Gate 2 behaviors completed 11 tests successfully. It is not a fresh checkout of the GitHub repository. GitHub Actions has been configured for Python 3.11, 3.12 and 3.13, but no completed hosted run has yet been observed.

## Not yet implemented
Trained LLM adapter, live research crawler, verified claim-to-source entailment, Sanskrit parser, world model, dynamic multi-agent runtime, complete privacy/retention controls, cryptographic owner approvals, physical robotics, quantum hardware integration and consciousness measurement.
