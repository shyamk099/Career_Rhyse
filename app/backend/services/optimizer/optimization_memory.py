# optimization_memory.py
from dataclasses import dataclass, field
from typing import Dict, List, Optional

@dataclass
class IterationRecord:
    iteration_index: int
    resume_text: str
    overall_score: float
    pillar_scores: Dict[str, float]
    signals_applied: List[dict]
    diff_report: dict = field(default_factory=dict)

class OptimizationMemory:
    """
    Manages iteration history, allowing safe rollbacks to the best scoring state.
    """
    def __init__(self):
        self.history: List[IterationRecord] = []

    def record_iteration(self, record: IterationRecord) -> None:
        self.history.append(record)

    def get_best_iteration(self) -> Optional[IterationRecord]:
        if not self.history:
            return None
        return max(self.history, key=lambda r: r.overall_score)

    def get_last_iteration(self) -> Optional[IterationRecord]:
        if not self.history:
            return None
        return self.history[-1]

    def clear(self) -> None:
        self.history.clear()
