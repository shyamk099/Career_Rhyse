# ats_feedback_engine.py
from dataclasses import dataclass, field
from typing import List

@dataclass
class FeedbackMetric:
    category: str
    metric_name: str
    current_score: float
    target_score: float
    gap_value: float
    actionable_remedy: str

@dataclass
class FeedbackReport:
    score_version: str
    overall_score: float
    ats_compatibility_score: float
    content_quality_score: float
    gaps: List[FeedbackMetric] = field(default_factory=list)

class AtsFeedbackEngine:
    """
    Parses emulator output structures into actionable gaps.
    """
    def __init__(self, score_version: str = "v2.0"):
        self.score_version = score_version

    def analyze_score_output(self, raw_score_data: dict) -> FeedbackReport:
        pillar1 = raw_score_data.get("ats_compatibility", {})
        pillar2 = raw_score_data.get("content_quality", {})
        
        overall = float(raw_score_data.get("overall_score", 0.0))
        p1_score = float(pillar1.get("score", 0.0))
        p2_score = float(pillar2.get("score", 0.0))
        
        gaps = []
        
        # Hard skills check
        keyword_score = float(pillar1.get("keyword_score", 0.0))
        if keyword_score < 90.0:
            gaps.append(
                FeedbackMetric(
                    category="ats_compatibility",
                    metric_name="keyword_score",
                    current_score=keyword_score,
                    target_score=90.0,
                    gap_value=90.0 - keyword_score,
                    actionable_remedy="Rephrase adjacent evidence to match Job Description keywords or add structural mappings."
                )
            )
            
        # Weak verbs check
        verb_score = float(pillar2.get("action_verb_score", 0.0))
        if verb_score < 90.0:
            gaps.append(
                FeedbackMetric(
                    category="content_quality",
                    metric_name="action_verb_score",
                    current_score=verb_score,
                    target_score=90.0,
                    gap_value=90.0 - verb_score,
                    actionable_remedy="Strengthen weak experience bullets using verbs from target list (e.g. Led, Designed, Built)."
                )
            )
            
        return FeedbackReport(
            score_version=self.score_version,
            overall_score=overall,
            ats_compatibility_score=p1_score,
            content_quality_score=p2_score,
            gaps=gaps
        )
