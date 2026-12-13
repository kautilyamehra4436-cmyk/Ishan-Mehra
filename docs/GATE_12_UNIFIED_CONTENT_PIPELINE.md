# Unified Content Pipeline — Gate 12 proposal

## Purpose
Create two coordinated outputs from one approved research record:
1. a YouTube episode draft;
2. a VISHNU ANANTA story/scene knowledge module.

The module is an adapter above the existing source review, claim approval and model gateway. It does not replace the research ledger or model runtime.

## Data flow
Approved source document + approved claims -> configured ModelGateway -> strict JSON validation -> one immutable content package -> human review log.

## Controls
- Source document must have state APPROVED and a matching SHA-256 content hash.
- Every claim must be explicitly APPROVED.
- Every output section/scene must reference approved claim IDs.
- Every output section/scene must include verbatim excerpts found in the approved source.
- Model output remains UNVERIFIED_MODEL_OUTPUT.
- YouTube and VISHNU ANANTA outputs remain drafts; no publishing, upload, channel access or external side effects.
- VISHNU ANANTA visual scenes are labelled ARTISTIC_RECONSTRUCTION_NOT_HISTORICAL_RECORD.
- Reviews are append-only and do not enable publication.
- The model gateway is injected; local Ollama remains the preferred zero-subscription path when available. A mock adapter is used only in tests.

## Limitations
Verbatim quote checks do not prove that narration entails the source. Human review remains mandatory. This module does not render video/3D, create a YouTube channel, train model weights, or perform continuous self-learning. Review events can later be used as curated feedback data, but training requires a separate versioned dataset and evaluation gate.

## Validation
tests/test_unified_content_pipeline.py covers approved-source gating, approved-claim gating, source-hash integrity, claim-reference validation, exact quote checks, unavailable model behavior, and append-only review records.
