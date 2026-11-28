"""Reproducible experiment specification and result validation."""
from dataclasses import dataclass
import math

@dataclass(frozen=True)
class ExperimentSpec:
    experiment_id: str
    hypothesis: str
    null_hypothesis: str
    baseline: str
    control: str
    metric: str
    success_threshold: float
    dataset_provenance: str
    def __post_init__(self):
        for name in ("experiment_id","hypothesis","null_hypothesis","baseline","control","metric","dataset_provenance"):
            if not getattr(self,name).strip(): raise ValueError(f"{name} is required")
        if not math.isfinite(self.success_threshold): raise ValueError("threshold must be finite")

def evaluate_experiment(spec: ExperimentSpec, baseline_value: float, treatment_value: float) -> dict:
    """Compare a scalar metric; caller defines direction and threshold as absolute gain."""
    if not math.isfinite(baseline_value) or not math.isfinite(treatment_value):
        raise ValueError("measurements must be finite")
    gain=treatment_value-baseline_value
    return {"experiment_id":spec.experiment_id,"metric":spec.metric,
      "baseline":baseline_value,"treatment":treatment_value,"absolute_gain":gain,
      "threshold":spec.success_threshold,"threshold_met":gain>=spec.success_threshold,
      "interpretation":"DESCRIPTIVE_ONLY_NO_CAUSAL_CLAIM",
      "dataset_provenance":spec.dataset_provenance}
