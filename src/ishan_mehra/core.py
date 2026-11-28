"""Deterministic core pipeline; not a trained language model."""
from dataclasses import dataclass, field
from enum import Enum
from typing import Any
import heapq, uuid

class EvidenceGrade(str, Enum):
    A="A"; B="B"; C="C"; D="D"; E="E"

@dataclass(frozen=True)
class Evidence:
    source: str
    grade: EvidenceGrade
    excerpt: str = ""
    source_date: str | None = None
    def __post_init__(self):
        if not isinstance(self.source,str) or not self.source.strip(): raise ValueError("source required")
        if not isinstance(self.grade,EvidenceGrade): raise TypeError("grade must be EvidenceGrade")

@dataclass(frozen=True)
class Claim:
    text: str
    evidence: tuple[Evidence,...] = ()
    def __post_init__(self):
        if not isinstance(self.text,str) or not self.text.strip(): raise ValueError("claim text required")
        if not isinstance(self.evidence,tuple) or any(not isinstance(x,Evidence) for x in self.evidence):
            raise TypeError("evidence must be tuple of Evidence")

@dataclass(frozen=True)
class TaskRequest:
    text: str
    task_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    language: str = "auto"
    def __post_init__(self):
        if not isinstance(self.text,str) or not self.text.strip(): raise ValueError("task text required")
        if len(self.text)>10000: raise ValueError("task too long")

class RITA:
    @staticmethod
    def order(graph: dict[str,list[str]]) -> list[str]:
        if not isinstance(graph,dict): raise TypeError("graph must be dict")
        indegree={n:0 for n in graph}; children={n:[] for n in graph}
        for node,deps in graph.items():
            if not isinstance(node,str) or not isinstance(deps,list): raise ValueError("invalid graph")
            for dep in deps:
                if dep not in graph: raise ValueError(f"unknown dependency {node}->{dep}")
                indegree[node]+=1; children[dep].append(node)
        ready=[n for n,d in indegree.items() if d==0]; heapq.heapify(ready); out=[]
        while ready:
            n=heapq.heappop(ready); out.append(n)
            for child in sorted(children[n]):
                indegree[child]-=1
                if indegree[child]==0: heapq.heappush(ready,child)
        if len(out)!=len(graph): raise ValueError("dependency cycle detected")
        return out

class IshanMehraEngine:
    FLOW={"VAK":[],"MANAS":["VAK"],"BUDDHI":["MANAS"],"PRAMANA":["BUDDHI"],
          "SAKSHI":["PRAMANA"],"RITA":["SAKSHI"],"AHAMKARA":["RITA"],"YANTRA":["AHAMKARA"]}
    def process(self, request: TaskRequest, claims: list[Claim] | None=None) -> dict[str,Any]:
        if not isinstance(request,TaskRequest): raise TypeError("TaskRequest required")
        claims=[] if claims is None else claims
        if not isinstance(claims,list) or any(not isinstance(c,Claim) for c in claims):
            raise TypeError("claims must be list of Claim")
        evidence=[]; unverified=[]
        for c in claims:
            if not c.evidence:
                unverified.append(c.text); evidence.append({"claim":c.text,"status":"UNVERIFIED","grade":"E"})
            else:
                best=min(c.evidence,key=lambda e:list(EvidenceGrade).index(e.grade))
                evidence.append({"claim":c.text,"status":"SOURCE_ATTACHED_NOT_VERIFIED","grade":best.grade.value,"source":best.source})
        return {"project":"Ishan Mehra","task_id":request.task_id,"objective":request.text.strip(),
          "language":request.language,"module_order":RITA.order(self.FLOW),
          "plan":["understand","gather evidence","challenge assumptions","test","review","report"],
          "evidence":evidence,"review":{"passed":not unverified,"unverified_claims":unverified},
          "system_boundary":"Deterministic research scaffold; no trained LLM or consciousness claim.",
          "status":"REVIEW_REQUIRED" if unverified else "PLAN_READY"}
