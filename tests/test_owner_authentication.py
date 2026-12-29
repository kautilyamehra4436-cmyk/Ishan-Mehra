from ishan_mehra.omega_control.owner_authentication import (
    OwnerAuthChallenge, VerifiedOwnerAssertion, verify_owner_assertion,
)

class FakeVerifier:
    def __init__(self, result): self.result = result
    def verify(self, assertion, challenge): return self.result

class FakeNonceStore:
    def __init__(self, accepted=True): self.accepted, self.calls = accepted, []
    def consume(self, nonce, expires_at):
        self.calls.append((nonce, expires_at))
        return self.accepted

def challenge():
    return OwnerAuthChallenge("ROOT_OWNER", "omega-android", "nonce-1",
                              "deploy", "digest-1", 1000, 1100)

def verified(**overrides):
    values = dict(subject="ROOT_OWNER", audience="omega-android", nonce="nonce-1",
        action="deploy", payload_digest="digest-1", authenticated_at=1000,
        expires_at=1050, authenticator_id="passkey-1", user_present=True,
        user_verified=True, phishing_resistant=True)
    values.update(overrides)
    return VerifiedOwnerAssertion(**values)

def check(result=None, store=None, ch=None, now=1010):
    store = store or FakeNonceStore()
    ok = verify_owner_assertion(assertion=object(), challenge=ch or challenge(),
        verifier=FakeVerifier(result or verified()), nonce_store=store,
        expected_owner_id="ROOT_OWNER", expected_audience="omega-android", now=now)
    return ok, store

def test_valid_assertion_is_accepted_and_nonce_consumed():
    ok, store = check()
    assert ok is True
    assert store.calls == [("nonce-1", 1100)]

def test_missing_verifier_or_nonce_store_fails_closed():
    assert not verify_owner_assertion(assertion=object(), challenge=challenge(),
        verifier=None, nonce_store=FakeNonceStore(), expected_owner_id="ROOT_OWNER",
        expected_audience="omega-android", now=1010)
    assert not verify_owner_assertion(assertion=object(), challenge=challenge(),
        verifier=FakeVerifier(verified()), nonce_store=None, expected_owner_id="ROOT_OWNER",
        expected_audience="omega-android", now=1010)

def test_wrong_owner_audience_action_or_payload_is_rejected():
    for change in ({"subject": "OTHER"}, {"audience": "other"},
                   {"action": "merge"}, {"payload_digest": "changed"}):
        ok, store = check(result=verified(**change))
        assert not ok
        assert store.calls == []

def test_missing_user_verification_or_phishing_resistance_is_rejected():
    for change in ({"user_present": False}, {"user_verified": False},
                   {"phishing_resistant": False}):
        ok, store = check(result=verified(**change))
        assert not ok
        assert store.calls == []

def test_stale_or_expired_assertion_is_rejected():
    ok, store = check(result=verified(authenticated_at=800))
    assert not ok and store.calls == []
    ok, store = check(result=verified(expires_at=1009))
    assert not ok and store.calls == []

def test_assertion_must_be_created_after_challenge_issue_time():
    newer_challenge = OwnerAuthChallenge("ROOT_OWNER", "omega-android", "nonce-1",
        "deploy", "digest-1", 1005, 1100)
    ok, store = check(ch=newer_challenge, result=verified(authenticated_at=1000))
    assert not ok
    assert store.calls == []

def test_expired_or_overlong_challenge_is_rejected():
    for ch in (OwnerAuthChallenge("ROOT_OWNER", "omega-android", "n", "deploy", "d", 900, 1009),
               OwnerAuthChallenge("ROOT_OWNER", "omega-android", "n", "deploy", "d", 900, 1301)):
        ok, store = check(ch=ch)
        assert not ok and store.calls == []

def test_replayed_nonce_is_rejected_by_atomic_store():
    ok, store = check(store=FakeNonceStore(accepted=False))
    assert not ok
    assert store.calls == [("nonce-1", 1100)]

def test_verifier_exception_fails_closed():
    class BrokenVerifier:
        def verify(self, assertion, challenge): raise RuntimeError("verification unavailable")
    store = FakeNonceStore()
    assert not verify_owner_assertion(assertion=object(), challenge=challenge(),
        verifier=BrokenVerifier(), nonce_store=store, expected_owner_id="ROOT_OWNER",
        expected_audience="omega-android", now=1010)
    assert store.calls == []
