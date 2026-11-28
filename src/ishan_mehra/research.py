"""Falsifiable research-plan builder; no web research is performed here."""
from dataclasses import dataclass
@dataclass(frozen=True)
class ResearchQuestion:
    question:str
    hypothesis:str
    null_hypothesis:str
    measurable_outcome:str
    def __post_init__(self):
        for k in ("question","hypothesis","null_hypothesis","measurable_outcome"):
            if not getattr(self,k).strip(): raise ValueError(f"{k} required")
def build_research_plan(q):
    return {"question":q.question,"hypothesis":q.hypothesis,"null_hypothesis":q.null_hypothesis,
      "measurable_outcome":q.measurable_outcome,
      "steps":["define variables","review primary sources","pre-register method","run baseline",
      "run intervention","analyze confounders","replicate independently","publish limitations"],
      "controls":["baseline","control condition","predefined metrics","data provenance","reproducible logs"],
      "status":"DESIGN_ONLY_NOT_EXECUTED"}
