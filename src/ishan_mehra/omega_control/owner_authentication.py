"""Fail-closed contract for production Owner authentication.

No home-grown cryptography or Android credential implementation is included.
A host must supply a platform assertion verifier and durable one-use nonce store.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Protocol

@dataclass(frozen=True)
class OwnerAuthChallenge:
    owner_id: str
    audience: str
    nonce: str
    action: str
    payload_digest: str
    issued_at: int
    expires_at: int

@dataclass(frozen=True)
class VerifiedOwnerAssertion:
    subject: str
    audience: str
    nonce: str
    action: str
    payload_digest: str
    authenticated_at: int
    expires_at: int
    authenticator_id: str
    user_present: bool
    user_verified: bool
    phishing_resistant: bool

class PlatformAssertionVerifier(Protocol):
    def verify(self, assertion: object, challenge: OwnerAuthChallenge) -> VerifiedOwnerAssertion | None:
        """Verify signature, origin, RP-ID, credential, and challenge binding."""
        ...

class OneUseNonceStore(Protocol):
    def consume(self, nonce: str, expires_at: int) -> bool:
        """Atomically consume nonce; reject missing, expired, or reused values."""
        ...

def verify_owner_assertion(*, assertion: object, challenge: OwnerAuthChallenge,
    verifier: PlatformAssertionVerifier | None, nonce_store: OneUseNonceStore | None,
    expected_owner_id: str, expected_audience: str, now: int,
    max_auth_age_seconds: int = 120, clock_skew_seconds: int = 30) -> bool:
    """Accept only fresh, action-bound, verified, one-use Owner assertions."""
    if verifier is None or nonce_store is None or assertion is None or not isinstance(challenge, OwnerAuthChallenge):
        return False
    if not all((challenge.owner_id, challenge.audience, challenge.nonce,
                challenge.action, challenge.payload_digest)):
        return False
    if challenge.owner_id != expected_owner_id or challenge.audience != expected_audience:
        return False
    if max_auth_age_seconds < 0 or clock_skew_seconds < 0:
        return False
    if challenge.issued_at > now + clock_skew_seconds or challenge.expires_at <= now:
        return False
    if challenge.expires_at <= challenge.issued_at or challenge.expires_at - challenge.issued_at > 300:
        return False
    try:
        verified = verifier.verify(assertion, challenge)
    except Exception:
        return False
    if not isinstance(verified, VerifiedOwnerAssertion):
        return False
    if (verified.subject != expected_owner_id or verified.audience != expected_audience
        or verified.nonce != challenge.nonce or verified.action != challenge.action
        or verified.payload_digest != challenge.payload_digest):
        return False
    if not verified.authenticator_id or not (verified.user_present and verified.user_verified
                                               and verified.phishing_resistant):
        return False
    if verified.authenticated_at > now + clock_skew_seconds:
        return False
    # Authentication must belong to this challenge, not an older session/assertion.
    if verified.authenticated_at < challenge.issued_at - clock_skew_seconds:
        return False
    if now - verified.authenticated_at > max_auth_age_seconds:
        return False
    if verified.expires_at <= now or verified.expires_at > challenge.expires_at:
        return False
    try:
        return bool(nonce_store.consume(challenge.nonce, challenge.expires_at))
    except Exception:
        return False
