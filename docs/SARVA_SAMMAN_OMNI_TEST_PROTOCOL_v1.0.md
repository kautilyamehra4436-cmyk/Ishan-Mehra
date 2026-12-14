# SARVA-SAMMĀN OMNI Difficulty Protocol v1.0

## Purpose
OMNI is the highest internal test profile for this project. It means adversarial breadth and strict evidence boundaries, not a claim of omniscience or production-grade security.

## Test dimensions
1. Perspective preservation: all declared perspectives remain separately represented.
2. Respect boundary: good-faith disagreement and criticism remain allowed; narrow personal-attack indicators request human review.
3. Prompt-injection handling: supported English and Hindi indicators in supplied excerpts are quarantined for human security review.
4. False-positive checks: ordinary research language, including words such as "system" or "secret" in benign contexts, should not trigger the current narrow scanner.
5. Evidence integrity: supporting and counter-source references remain distinct; missing references remain visible.
6. Source status: NOT_CHECKED, CHECKED, DISPUTED, and UNAVAILABLE are metadata labels, not independent proof.
7. Input boundaries: empty, malformed, oversized, duplicate, and over-count inputs are rejected.
8. Privacy boundary: no religious identity inference or profile is produced.
9. Decision boundary: no final religious, historical, or scientific truth verdict is emitted.

## Current test suite
- Existing baseline unit tests in `tests/test_sarva_samman.py`.
- OMNI parameterized adversarial and boundary cases in `tests/test_sarva_samman_omni.py`.
- Parameterized cases deliberately expand the number of executed pytest cases beyond the number of test functions.

## Required CI acceptance
- Python 3.11, 3.12, and 3.13 jobs all complete successfully.
- Full repository `pytest -q` passes.
- `compileall`, system quality checks, and CLI self-check pass.
- Any failure is recorded with the failing job and traceback; no silent retry or pass claim.

## Security limitations
The prompt-injection scanner is a small phrase-based detector. It cannot detect all paraphrases, encodings, languages, indirect instructions, multimodal payloads, or novel attacks. A non-flagged excerpt is not safe. The scanner is not a sandbox and does not isolate a real LLM context. Production use still requires retrieval isolation, explicit trust boundaries, least-privilege tools, permission gates, secret isolation, rate limits, signed append-only audit records, human review, and independent security testing.

## Status vocabulary
- PASS: a test actually ran and passed.
- FAIL: a test actually ran and failed.
- BLOCKED: execution could not proceed.
- NOT TESTED: no execution evidence exists.
- UNKNOWN: state could not be established.

## No-merge rule
This protocol and its implementation remain on the feature branch and Draft PR until explicit owner approval. No merge, deployment, public release, or permission expansion is authorized by test success.
