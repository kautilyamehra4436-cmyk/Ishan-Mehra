import pytest
from ishan_mehra import IshanMehraEngine,TaskRequest,Claim,Evidence,EvidenceGrade,MemoryStore,SafetyGate
from ishan_mehra.core import RITA
from ishan_mehra.research import ResearchQuestion,build_research_plan
from ishan_mehra.safety import ActionRequest

def test_pipeline():
    r=IshanMehraEngine().process(TaskRequest("study yantra"))
    assert r["project"]=="Ishan Mehra" and r["module_order"][0]=="VAK" and r["status"]=="PLAN_READY"
def test_unsupported_claim_flagged():
    r=IshanMehraEngine().process(TaskRequest("check"),[Claim("AI is conscious")])
    assert r["status"]=="REVIEW_REQUIRED" and r["review"]["unverified_claims"]==["AI is conscious"]
def test_source_is_not_proof():
    e=Evidence("primary text",EvidenceGrade.A)
    r=IshanMehraEngine().process(TaskRequest("check"),[Claim("verse exists",(e,))])
    assert r["evidence"][0]["status"]=="SOURCE_ATTACHED_NOT_VERIFIED"
def test_cycle_and_unknown_dependency():
    with pytest.raises(ValueError): RITA.order({"a":["b"],"b":["a"]})
    with pytest.raises(ValueError): RITA.order({"a":["missing"]})
def test_memory_provenance(tmp_path):
    m=MemoryStore(tmp_path/"memory.sqlite"); m.put("semantic","sutra",{"verse":"1.2"},"research note")
    assert m.get("semantic","sutra")["value"]["verse"]=="1.2"; m.close()
def test_safety_gate():
    g=SafetyGate()
    assert not g.authorize(ActionRequest("shell",{}))["authorized"]
    assert not g.authorize(ActionRequest("local_calculation",{"expression":"1+1"}),True)["authorized"]
def test_research_plan_is_not_execution():
    q=ResearchQuestion("Does focus help?","accuracy improves","no change","benchmark accuracy")
    assert build_research_plan(q)["status"]=="DESIGN_ONLY_NOT_EXECUTED"
