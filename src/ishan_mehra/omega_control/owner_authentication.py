"""Fail-closed contract for a host-verified OMEGA Owner authentication ceremony.

This module does not implement WebAuthn, cryptography, Android UI, or persistence.
Production hosts must provide a maintained verifier and an atomic durable nonce store.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


MAX_CHALLENGE_LIFETIME_SECONDS = 300
DEFAULT_MAX_AUTH_AGE_SECONDS = 120
DEFAULT_CLOCK_SKEW_SECONDS = 30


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
    def verify(
        self, assertion: object, challenge: OwnerAuthChallenge
    ) -> VerifiedOwnerAssertion | None:
        """Verify signature, origin, RP-ID, credential, and challenge binding."""
        ...


class OneUseNonceStore(Protocol):
    def consume(self, nonce: str, expires_at: int) -> bool:
        """Atomically consume nonce; reject missing, expired, or reused values."""
        ...


def _is_int(value: object) -> bool:
    """Reject bool, which is an int subclass in Python."""
    return isinstance(value, int) and not isinstance(value, bool)


def _is_sha256_digest(value: object) -> bool:
    return (
        isinstance(value, str)
        and len(value) == 64
        and all(char in "0123456789abcdef" for char in value)
    )


def _valid_challenge(challenge: OwnerAuthChallenge) -> bool:
    text_fields = (
        challenge.owner_id,
        challenge.audience,
        challenge.nonce,
        challenge.action,
    )
    if not all(isinstance(value, str) and value.strip() for value in text_fields):
        return False
    if not _is_sha256_digest(challenge.payload_digest):
        return False
    if not _is_int(challenge.issued_at) or not _is_int(challenge.expires_at):
        return False
    lifetime = challenge.expires_at - challenge.issued_at
    return 0 < lifetime <= MAX_CHALLENGE_LIFETIME_SECONDS


def _valid_verified_assertion(value: VerifiedOwnerAssertion) -> bool:
    text_fields = (
        value.subject,
        value.audience,
        value.nonce,
        value.action,
        value.authenticator_id,
    )
    if not all(isinstance(item, str) and item.strip() for item in text_fields):
        return False
    if not _is_sha256_digest(value.payload_digest):
        return False
    if not _is_int(value.authenticated_at) or not _is_int(value.expires_at):
        return False
    if value.expires_at <= value.authenticated_at:
        return False
    return all(
        type(flag) is bool
        for flag in (value.user_present, value.user_verified, value.phishing_resistant)
    )


def verify_owner_assertion(
    *,
    assertion: object,
    challenge: OwnerAuthChallenge,
    verifier: PlatformAssertionVerifier | None,
    nonce_store: OneUseNonceStore | None,
    expected_owner_id: str,
    expected_audience: str,
    now: int,
    max_auth_age_seconds: int = DEFAULT_MAX_AUTH_AGE_SECONDS,
    clock_skew_seconds: int = DEFAULT_CLOCK_SKEW_SECONDS,
) -> bool:
    """Accept only fresh, action-bound, verified, one-use Owner assertions.

    All malformed inputs, dependency failures, and non-literal-True nonce-store
    results are denied. The verifier remains responsible for cryptographic and
    WebAuthn protocol validation; this function validates the returned contract.
    """
    if verifier is None or nonce_store is None or assertion is None:
        return False
    if not isinstance(challenge, OwnerAuthChallenge) or not _valid_challenge(challenge):
        return False
    if not isinstance(expected_owner_id, str) or not expected_owner_id.strip():
        return False
    if not isinstance(expected_audience, str) or not expected_audience.strip():
        return False
    if not _is_int(now) or not _is_int(max_auth_age_seconds) or not _is_int(clock_skew_seconds):
        return False
    if max_auth_age_seconds < 0 or clock_skew_seconds < 0:
        return False
    if challenge.owner_id != expected_owner_id or challenge.audience != expected_audience:
        return False
    if challenge.issued_at > now + clock_skew_seconds or challenge.expires_at <= now:
        return False

    try:
        verified = verifier.verify(assertion, challenge)
    except Exception:
        return False
    if not isinstance(verified, VerifiedOwnerAssertion) or not _valid_verified_assertion(verified):
        return False
    if (
        verified.subject != expected_owner_id
        or verified.audience != expected_audience
        or verified.nonce != challenge.nonce
        or verified.action != challenge.action
        or verified.payload_digest != challenge.payload_digest
    ):
        return False
    if not (verified.user_present and verified.user_verified and verified.phishing_resistant):
        return False
    if verified.authenticated_at < challenge.issued_at:
        return False
    if verified.authenticated_at > now + clock_skew_seconds:
        return False
    if now - verified.authenticated_at > max_auth_age_seconds:
        return False
    if verified.expires_at <= now or verified.expires_at > challenge.expires_at:
        return False

    try:
        # Do not coerce truthy values (e.g. "false" or 1) into authorization.
        return nonce_store.consume(challenge.nonce, challenge.expires_at) is True
    except Exception:
        return False
