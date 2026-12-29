import pytest

from ishan_mehra.omega_control.owner_authentication import (
    OwnerAuthChallenge,
    VerifiedOwnerAssertion,
    verify_owner_assertion,
)


DIGEST = "a" * 64


class FakeVerifier:
    def __init__(self, result):
        self.result = result

    def verify(self, assertion, challenge):
        return self.result


class FakeNonceStore:
    def __init__(self, accepted=True):
        self.accepted = accepted
        self.calls = []

    def consume(self, nonce, expires_at):
        self.calls.append((nonce, expires_at))
        return self.accepted


def challenge(**overrides):
    values = dict(
        owner_id="ROOT_OWNER", audience="omega-android", nonce="nonce-1",
        action="deploy", payload_digest=DIGEST, issued_at=1000, expires_at=1100,
    )
    values.update(overrides)
    return OwnerAuthChallenge(**values)


def verified(**overrides):
    values = dict(
        subject="ROOT_OWNER", audience="omega-android", nonce="nonce-1",
        action="deploy", payload_digest=DIGEST, authenticated_at=1000,
        expires_at=1050, authenticator_id="passkey-1", user_present=True,
        user_verified=True, phishing_resistant=True,
    )
    values.update(overrides)
    return VerifiedOwnerAssertion(**values)


def check(result=None, store=None, ch=None, now=1010, **kwargs):
    store = store if store is not None else FakeNonceStore()
    ok = verify_owner_assertion(
        assertion=object(), challenge=ch if ch is not None else challenge(),
        verifier=FakeVerifier(verified() if result is None else result),
        nonce_store=store, expected_owner_id="ROOT_OWNER",
        expected_audience="omega-android", now=now, **kwargs,
    )
    return ok, store


def test_valid_assertion_is_accepted_and_nonce_consumed():
    ok, store = check()
    assert ok is True
    assert store.calls == [("nonce-1", 1100)]


def test_missing_dependencies_or_assertion_fail_closed():
    common = dict(challenge=challenge(), expected_owner_id="ROOT_OWNER",
                  expected_audience="omega-android", now=1010)
    assert not verify_owner_assertion(assertion=object(), verifier=None,
        nonce_store=FakeNonceStore(), **common)
    assert not verify_owner_assertion(assertion=object(), verifier=FakeVerifier(verified()),
        nonce_store=None, **common)
    assert not verify_owner_assertion(assertion=None, verifier=FakeVerifier(verified()),
        nonce_store=FakeNonceStore(), **common)


@pytest.mark.parametrize("change", [
    {"subject": "OTHER"}, {"audience": "other"}, {"nonce": "other"},
    {"action": "merge"}, {"payload_digest": "b" * 64},
])
def test_identity_and_exact_action_binding(change):
    ok, store = check(result=verified(**change))
    assert not ok and store.calls == []


@pytest.mark.parametrize("change", [
    {"user_present": False}, {"user_verified": False},
    {"phishing_resistant": False}, {"authenticator_id": ""},
])
def test_authenticator_assurance_is_required(change):
    ok, store = check(result=verified(**change))
    assert not ok and store.calls == []


def test_assertion_cannot_predate_challenge_or_be_stale_or_expired():
    for result in (
        verified(authenticated_at=999),
        verified(authenticated_at=800),
        verified(expires_at=1009),
    ):
        ok, store = check(result=result)
        assert not ok and store.calls == []


@pytest.mark.parametrize("ch", [
    challenge(issued_at=900, expires_at=900),
    challenge(issued_at=900, expires_at=1201),
    challenge(issued_at=True),
    challenge(expires_at=False),
    challenge(owner_id=" "),
    challenge(nonce=""),
    challenge(payload_digest="not-a-sha256-digest"),
])
def test_malformed_challenge_is_rejected_before_verifier(ch):
    ok, store = check(ch=ch)
    assert not ok and store.calls == []


@pytest.mark.parametrize("result", [
    verified(authenticated_at=True),
    verified(expires_at=False),
    verified(payload_digest="bad"),
    verified(authenticator_id=" "),
    verified(user_verified=1),
])
def test_malformed_verified_contract_is_rejected(result):
    ok, store = check(result=result)
    assert not ok and store.calls == []


def test_wrong_owner_or_audience_on_challenge_is_rejected():
    for ch in (challenge(owner_id="OTHER"), challenge(audience="other")):
        ok, store = check(ch=ch)
        assert not ok and store.calls == []


def test_expired_or_future_challenge_is_rejected():
    for ch, now in ((challenge(expires_at=1009), 1010),
                    (challenge(issued_at=1041, expires_at=1100), 1010)):
        ok, store = check(ch=ch, now=now)
        assert not ok and store.calls == []


def test_future_authentication_and_invalid_age_configuration_are_rejected():
    ok, store = check(result=verified(authenticated_at=1041))
    assert not ok and store.calls == []
    for kwargs in ({"max_auth_age_seconds": -1}, {"clock_skew_seconds": -1},
                   {"max_auth_age_seconds": True}):
        ok, store = check(**kwargs)
        assert not ok and store.calls == []


def test_nonce_store_must_return_literal_true():
    for response in (False, None, 1, "true"):
        ok, store = check(store=FakeNonceStore(response))
        assert not ok
        assert store.calls == [("nonce-1", 1100)]


def test_nonce_store_exception_fails_closed():
    class BrokenStore:
        def consume(self, nonce, expires_at):
            raise RuntimeError("store unavailable")

    ok, store = check(store=BrokenStore())
    assert not ok


def test_verifier_exception_or_unexpected_result_fails_closed():
    class BrokenVerifier:
        def verify(self, assertion, challenge):
            raise RuntimeError("verification unavailable")

    common = dict(assertion=object(), challenge=challenge(), nonce_store=FakeNonceStore(),
                  expected_owner_id="ROOT_OWNER", expected_audience="omega-android", now=1010)
    assert not verify_owner_assertion(verifier=BrokenVerifier(), **common)
    assert not verify_owner_assertion(verifier=FakeVerifier({"verified": True}), **common)


def test_authentication_expiry_cannot_exceed_challenge_expiry():
    ok, store = check(result=verified(expires_at=1101))
    assert not ok and store.calls == []


def test_zero_max_auth_age_only_allows_current_timestamp():
    ok, store = check(result=verified(authenticated_at=1010), now=1010,
                      max_auth_age_seconds=0)
    assert ok and store.calls == [("nonce-1", 1100)]
