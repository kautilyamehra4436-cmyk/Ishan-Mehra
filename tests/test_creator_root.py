from ishan_mehra.creator_root import Component, CreatorRootGate


def make_gate():
    def verify_creator(owner_id, proof):
        return owner_id == "creator-1" and proof == "test-proof"

    def verify_approval(ref, owner_id, action, component_id, payload_digest):
        return (
            ref == "approval-1"
            and owner_id == "creator-1"
            and action == "payment"
            and component_id == "finance"
            and len(payload_digest) == 64
        )

    gate = CreatorRootGate(
        creator_id="creator-1",
        verify_creator=verify_creator,
        verify_approval=verify_approval,
    )
    gate.register_component(
        Component("research", frozenset({"read_only_research"})),
        creator_proof="test-proof",
    )
    gate.register_component(
        Component("finance", frozenset({"payment"})),
        creator_proof="test-proof",
    )
    gate.set_paused(False, creator_proof="test-proof")
    return gate


def test_kernel_starts_paused_and_fails_closed_without_identity_provider():
    gate = CreatorRootGate(creator_id="creator-1")
    assert gate.paused is True
    try:
        gate.register_component(
            Component("research", frozenset({"read_only_research"})),
            creator_proof="anything",
        )
    except PermissionError:
        pass
    else:
        raise AssertionError("registration must fail without Creator verifier")


def test_registered_low_risk_capability_is_allowed_without_execution():
    gate = make_gate()
    result = gate.authorize(
        component_id="research",
        principal_id="creator-1",
        action="read_only_research",
        payload={"query": "public topic"},
    )
    assert result["allowed"] is True
    assert result["executed"] is False
    assert gate.verify_audit_chain() is True
    gate.close()


def test_unregistered_component_is_denied():
    gate = make_gate()
    result = gate.authorize(
        component_id="unknown",
        principal_id="creator-1",
        action="read_only_research",
        payload={},
    )
    assert result["allowed"] is False
    assert result["reason"] == "component_unregistered_or_disabled"
    gate.close()


def test_agent_cannot_perform_creator_only_privileged_action():
    gate = make_gate()
    result = gate.authorize(
        component_id="finance",
        principal_id="agent-ishan",
        action="payment",
        payload={"amount": 100},
        approval_ref="approval-1",
    )
    assert result["allowed"] is False
    assert result["reason"] == "creator_only_action"
    gate.close()


def test_privileged_action_requires_creator_proof_and_verified_approval():
    gate = make_gate()
    denied = gate.authorize(
        component_id="finance",
        principal_id="creator-1",
        action="payment",
        payload={"amount": 100},
        approval_ref="approval-1",
    )
    assert denied["allowed"] is False
    assert denied["reason"] == "creator_authentication_failed"

    allowed = gate.authorize(
        component_id="finance",
        principal_id="creator-1",
        action="payment",
        payload={"amount": 100},
        creator_proof="test-proof",
        approval_ref="approval-1",
    )
    assert allowed["allowed"] is True
    assert allowed["executed"] is False
    gate.close()


def test_payload_or_component_scope_mismatch_is_denied():
    gate = make_gate()
    result = gate.authorize(
        component_id="finance",
        principal_id="creator-1",
        action="payment",
        payload={"amount": 999},
        creator_proof="test-proof",
        approval_ref="approval-1",
    )
    assert result["allowed"] is False
    assert result["reason"] == "approval_invalid_or_unverifiable"
    gate.close()


def test_paused_kernel_denies_everything():
    gate = make_gate()
    gate.set_paused(True, creator_proof="test-proof")
    result = gate.authorize(
        component_id="research",
        principal_id="creator-1",
        action="read_only_research",
        payload={},
    )
    assert result["allowed"] is False
    assert result["reason"] == "root_kernel_paused"
    gate.close()


def test_audit_chain_detects_database_tampering():
    gate = make_gate()
    gate.authorize(
        component_id="research",
        principal_id="creator-1",
        action="read_only_research",
        payload={"query": "test"},
    )
    assert gate.verify_audit_chain() is True
    gate.db.execute("UPDATE creator_audit SET reason='rewritten' WHERE sequence=1")
    gate.db.commit()
    assert gate.verify_audit_chain() is False
    gate.close()
