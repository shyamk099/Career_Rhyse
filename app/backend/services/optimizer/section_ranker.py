# section_ranker.py
from dataclasses import dataclass
from typing import List

@dataclass
class SectionRank:
    section_name: str
    current_score_contribution: float
    potential_gain: float
    optimization_complexity: str        # "LOW" | "MEDIUM" | "HIGH"
    rank_score: float

class SectionRanker:
    """
    Ranks resume sections based on potential ATS score improvements.
    """
    def __init__(self, ats_compatibility: dict, content_quality: dict):
        self.ats_comp = ats_compatibility
        self.quality = content_quality

    def evaluate_sections(self) -> List[SectionRank]:
        keyword_score = self.ats_comp.get("keyword_score", 50.0)
        verb_score = self.quality.get("action_verb_score", 50.0)
        
        skills_gap = max(0.0, 100.0 - keyword_score)
        exp_gap = max(0.0, 100.0 - verb_score)
        
        ranks = [
            SectionRank(
                section_name="skills",
                current_score_contribution=keyword_score,
                potential_gain=skills_gap * 0.6,
                optimization_complexity="LOW",
                rank_score=(skills_gap * 0.6) / 1.0
            ),
            SectionRank(
                section_name="experience",
                current_score_contribution=verb_score,
                potential_gain=exp_gap * 0.4,
                optimization_complexity="MEDIUM",
                rank_score=(exp_gap * 0.4) / 2.0
            ),
            SectionRank(
                section_name="summary",
                current_score_contribution=70.0,
                potential_gain=10.0,
                optimization_complexity="LOW",
                rank_score=10.0 / 1.0
            )
        ]
        
        ranks.sort(key=lambda r: r.rank_score, reverse=True)
        return ranks
