# OMEGA Maryada Security Layer v1.0 — Review Branch

## Included
- Conservative Hindi/English exact-phrase triage. Hits are review signals only.
- Unmatched text remains review-required; it is never automatically marked safe.
- Append-only in-memory hash chain for local decision records.

## Explicit limits
- Phrase matching is not semantic understanding and will miss paraphrases, sarcasm,
  context, transliteration variants, quoted text, and adversarial spelling.
- False positives are possible. Human review is mandatory before a finding.
- Creator identity and approval still depend on externally supplied verifier callbacks.
  This branch does not implement identity proof, cryptographic signatures, or MFA.
- The audit chain is in-memory only. It is not durable or tamper-proof against a
  process owner or host compromise.
- No moderation or enforcement action is executed.

## Safety rule
A phrase match may request review; it cannot itself establish misconduct or authorize
warnings, restrictions, suspension, or revocation. Existing policy gate remains
fail-closed. Keep this branch separate and do not merge or deploy without Owner approval.
