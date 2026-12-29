# OMEGA Owner Authentication Boundary v1.0

**Status:** DESIGN + FAIL-CLOSED CONTRACT ONLY. Not production authentication.

## Objective
Bind each consequential approval to a fresh, cryptographically verified Owner
authentication ceremony, exact action, and canonical payload digest. A logged-in
session alone must not authorize a different action or changed payload.

## Android-first flow
1. OMEGA creates a random single-use challenge (at least 128 bits entropy)
   bound to Owner ID, audience, action, and payload digest. Lifetime <= 5 minutes.
2. Android invokes a platform passkey/WebAuthn ceremony; require user presence
   and user verification. Prefer phishing-resistant passkeys.
3. A trusted host verifier validates signed assertion, challenge, origin/RP ID,
   credential status, and allowed algorithm. Never trust client-supplied identity.
4. OMEGA checks Owner, audience, action, payload digest, freshness, expiry,
   and authenticator assurance. The assertion timestamp must not predate its
   challenge beyond the configured clock-skew allowance.
5. A durable server-side nonce store atomically consumes the challenge.
6. Only then may the existing approval adapter authorize the exact action.
   The adapter still does not execute it.
7. Audit decision, policy version, action digest, credential identifier, and
   timestamps. Never log assertion bytes, private keys, tokens, or biometrics.

## Required production components (not implemented)
- Android UI using Credential Manager/passkeys.
- HTTPS host endpoint with strict origin and RP-ID allowlists.
- PlatformAssertionVerifier backed by a maintained WebAuthn library.
- Durable atomic OneUseNonceStore with transactional uniqueness.
- Credential enrollment, recovery, revocation, and lost-device procedures.
- Rate limiting, abuse monitoring, secure sessions, key rotation.
- Independent security review and Android-device integration tests.

## Fail-closed rules
- Missing verifier, nonce store, identity, or assertion => DENY.
- Wrong Owner, audience, action, or payload digest => DENY.
- Expired, stale, replayed, or weakly verified assertion => DENY.
- Assertions predating their challenge beyond allowed clock skew => DENY.
- Agents/UI must never access low-level ApprovalLedger.grant directly.
- No consequential executor is connected by this change.
- Never use a local PIN, static secret, screenshot, or caller-provided owner_id
  as proof of identity.

## Threat model checkpoints
| Threat | Required mitigation |
|---|---|
| Replay | Atomic one-use nonce consumption |
| Phishing / origin spoofing | WebAuthn origin and RP-ID verification |
| Payload substitution | Challenge binds canonical payload digest |
| Wrong account | Exact subject and audience match |
| Stolen unlocked session | Fresh user verification per consequential approval |
| Lost phone | Credential revocation and recovery |
| Provider outage | Fail closed; no caller-identity fallback |

## Verification boundary
Unit tests use fake verifier and nonce-store implementations. They validate
OMEGA policy gates only, not cryptographic signatures, Android Credential
Manager, WebAuthn interoperability, server security, or production replay
resistance.

**Release gate:** remain draft until real host verifier, durable nonce store,
Android integration tests, recovery/revocation, and independent review pass.
