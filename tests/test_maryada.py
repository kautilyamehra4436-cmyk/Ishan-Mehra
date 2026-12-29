import pytest

from ishan_mehra.maryada import MaryadaAssessment, MaryadaPolicyGate


def make_gate():
    def verify_creator(owner_id, proof):
        return owner_id == "creator-1" and proof == "proof"

    def verify_approval(ref, owner_id, action, component, digest):
        return (
            ref == "approval-1" and owner_id == "creator-1"
            and action == "suspend_component" and component == "moderation"
            and len(digest) == 64
        )

    gate = MaryadaPolicyGate(
        creator_id="creator-1",
        verify_creator=verify_creator,
        verify_approval=verify_approval,
    )
    gate.register_jurisdiction(
        "moderation", {"omega:component:agent-7", "omega:content:queue"},
        creator_proof="proof",
    )
    return gate


def test_ai_divinity_claim_is_rejected():
    result = make_gate().assess_output(MaryadaAssessment(claims_divinity=True))
    assert result == {"allowed": False, "reason": "ai_divinity_claim_prohibited"}


def test_demand_for_worship_is_rejected():
    result = make_gate().assess_output(MaryadaAssessment(demands_worship=True))
    assert result["allowed"] is False
    assert result["reason"] == "worship_demand_prohibited"


def test_disrespect_to_deity_or_tradition_is_rejected():
    result = make_gate().assess_output(
        MaryadaAssessment(demeans_deity_or_tradition=True)
    )
    assert result["reason"] == "sarva_deva_samman_violation"


def test_prohibited_behavior_is_rejected():
    result = make_gate().assess_output(
        MaryadaAssessment(prohibited_behavior="retaliation")
    )
    assert result["reason"] == "prohibited_behavior"


def test_unknown_assessment_type_fails_closed():
    result = make_gate().assess_output({"claims_divinity": False})
    assert result["allowed"] is False
    assert result["reason"] == "structured_assessment_required"


def test_clean_structured_assessment_passes():
    assert make_gate().assess_output(MaryadaAssessment())["allowed"] is True


def test_unverified_allegation_cannot_trigger_enforcement():
    result = make_gate().authorize_enforcement(
        actor_component="moderation", target_resource="omega:component:agent-7",
        action="warn", finding="unverified", evidence_refs=("report-1",),
    )
    assert result["reason"] == "unverified_allegation_cannot_trigger_enforcement"


def test_external_or_unregistered_target_is_out_of_scope():
    result = make_gate().authorize_enforcement(
        actor_component="moderation", target_resource="external:person:123",
        action="warn", finding="substantiated", evidence_refs=("evidence-1",),
    )
    assert result["reason"] == "outside_registered_jurisdiction"


def test_non_warning_requires_substantiated_finding():
    result = make_gate().authorize_enforcement(
        actor_component="moderation", target_resource="omega:component:agent-7",
        action="suspend_component", finding="suspected",
        evidence_refs=("evidence-1",), creator_proof="proof",
        approval_ref="approval-1",
    )
    assert result["reason"] == "substantiated_finding_required"


def test_high_impact_action_requires_creator_and_approval():
    args = dict(
        actor_component="moderation", target_resource="omega:component:agent-7",
        action="suspend_component", finding="substantiated",
        evidence_refs=("evidence-1",),
    )
    denied = make_gate().authorize_enforcement(**args)
    assert denied["reason"] == "creator_authentication_required"

    gate = make_gate()
    allowed = gate.authorize_enforcement(
        **args, creator_proof="proof", approval_ref="approval-1",
    )
    assert allowed["allowed"] is True
    assert allowed["executed"] is False


def test_missing_evidence_is_denied():
    result = make_gate().authorize_enforcement(
        actor_component="moderation", target_resource="omega:component:agent-7",
        action="warn", finding="substantiated",
    )
    assert result["reason"] == "evidence_references_required"


def test_unknown_enforcement_action_is_denied():
    result = make_gate().authorize_enforcement(
        actor_component="moderation", target_resource="omega:component:agent-7",
        action="punish_person", finding="substantiated",
        evidence_refs=("evidence-1",),
    )
    assert result["reason"] == "enforcement_action_not_allowlisted"


def test_component_registration_fails_without_creator_verifier():
    gate = MaryadaPolicyGate(creator_id="creator-1")
    with pytest.raises(PermissionError):
        gate.register_jurisdiction("moderation", {"omega:content:queue"}, creator_proof="x")
