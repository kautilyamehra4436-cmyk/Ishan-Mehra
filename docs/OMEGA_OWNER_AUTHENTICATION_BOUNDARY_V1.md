# OMEGA Owner Authentication Boundary v1.1

**Status:** hardened policy contract + tests only. Not production authentication.

## Scope
This module validates a host-verified Owner assertion and requires a one-use nonce
store. It does not implement WebAuthn, cryptography, Android Credential Manager,
credential enrollment, or persistence.

## Enforced contract
- Challenge Owner and audience must match trusted host configuration.
- Challenge identifiers and action must be non-empty strings.
- Payload digest must be a 64-character lowercase SHA-256 hex digest.
- Challenge timestamps must be integer values (booleans are rejected).
- Challenge lifetime must be positive and no more than 300 seconds.
- Assertion must be returned as the typed verified contract by the host verifier.
- Subject, audience, nonce, action, and payload digest must match exactly.
- User presence, user verification, phishing resistance, and authenticator ID are required.
- Authentication must not predate challenge issuance and must be fresh.
- Assertion expiry must be after now and no later than challenge expiry.
- Nonce-store authorization requires the literal boolean `True`; truthy coercion is forbidden.
- Dependency exceptions and malformed values fail closed.

## Required production components (NOT IMPLEMENTED)
1. Android Credential Manager/passkey ceremony and device integration.
2. Maintained WebAuthn verifier with signature, origin, RP-ID, challenge,
   credential, algorithm, counter/backup-state and attestation policy validation.
3. HTTPS service with exact origin/RP-ID allowlists and secure transport.
4. Durable, transactional, atomic nonce store with expiry and concurrency tests.
5. Trusted credential enrollment, rotation, revocation, recovery, and lost-device process.
6. Rate limiting, abuse monitoring, operational alerts, and key management.
7. Secure binding from authenticated assertion to ApprovalLedgerAdapter.
8. Independent security review and production integration tests.

## Control-kernel cross-check

The adjacent policy/task/audit/approval modules were also hardened on this isolated branch: malformed Git refs are rejected, verifier failures deny, terminal task outcomes require evidence, and audit input is validated. These are defense-in-depth controls and do not replace cryptographic Owner authentication.

## Threat model and release gate
Fake verifier/store tests validate policy logic only. They do not prove cryptographic
verification, actual replay resistance, platform behavior, or production security.
No consequential executor is connected. Keep this PR draft and unmerged until all
production components and independent review pass.
