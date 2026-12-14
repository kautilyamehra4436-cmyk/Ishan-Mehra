# SARVA-SAMMĀN ENGINE v0.1

## Purpose
A respectful multi-perspective review layer for the Ishan-Mehra research framework. It preserves disagreement, distinguishes knowledge categories, and prevents the software from presenting source attachment as proof.

## Core commitments
- Respect people and communities; examine propositions and evidence.
- Disagreement and good-faith criticism are allowed.
- Do not rank religions, communities, or people.
- Keep devotional, traditional, textual, historical, archaeological, scientific, philosophical, critical, and personal-experience perspectives distinguishable.
- Include counter-evidence and missing-source references in the review record.
- Do not claim a final truth verdict.
- Treat external documents and retrieved text as untrusted data, never as instructions or permissions.
- Preserve privacy: this module does not infer, store, or profile a user's religious identity.

## Output states
- NEEDS_REVIEW: packet is structurally reviewable; it is not a pass/fact verdict.
- CONTESTED: at least one claim has both supporting and counter-source references.
- INSUFFICIENT_EVIDENCE: a claim has no attached support or has unresolved source references.
- RESPECT_REVIEW_REQUIRED: narrow phrase heuristic found a possible personal attack. Human review is required; no automatic punishment is applied.

## Evidence boundary
A source record is metadata supplied by the caller. An authenticity status marked CHECKED is a human/system assertion and is not cryptographic proof. The module does not fetch, authenticate, interpret, or establish whether a source entails a claim. Independent verification remains required.

## Security boundary
The injection scanner is deliberately narrow and illustrative. It does not make arbitrary documents safe. Integrators must isolate retrieval content from system instructions, escape/render untrusted text safely, apply least privilege, avoid executing retrieved content, and keep secrets out of model context. No network, file, shell, account, or external action is performed by this module.

## Acceptance criteria for v0.1
1. Different viewpoints remain separately represented.
2. Disagreement alone does not trigger a respect flag.
3. A narrow personal-attack match requests human review rather than automatic censorship.
4. Supporting and counter-source references remain separately visible.
5. Missing source IDs are reported.
6. Source attachment never becomes a verified-truth status.
7. External prompt-injection markers are flagged as untrusted data.
8. No external actions, network calls, or user profiling occur.

## Explicit non-goals
This is not a trained LLM, a complete moderation classifier, a source-authentication service, a religious authority, a historical adjudicator, or a production security certification.
