"""Deny-by-default authorization gate; no external action executor."""
from dataclasses import dataclass
@dataclass(frozen=True)
class ActionRequest:
    action:str
    payload:dict
    high_impact:bool=False
    human_approved:bool=False
class SafetyGate:
    ALLOWED={"local_calculation","local_markdown_report"}
    def authorize(self,r,emergency_stop=False):
        if emergency_stop: return {"authorized":False,"reason":"emergency_stop_active"}
        if r.action not in self.ALLOWED: return {"authorized":False,"reason":"not_allowlisted"}
        if r.high_impact and not r.human_approved: return {"authorized":False,"reason":"human_approval_required"}
        keys={"expression"} if r.action=="local_calculation" else {"title","content"}
        if set(r.payload)-keys: return {"authorized":False,"reason":"unknown_payload_fields"}
        return {"authorized":True,"reason":"allowlisted_low_risk"}
