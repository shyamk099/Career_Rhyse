"""
Resume Intelligence Model.
"""

from dataclasses import dataclass, field
from typing import List, Optional

@dataclass
class ResumeIntelligence:
    primary_domain: Optional[str] = None
    secondary_domains: List[str] = field(default_factory=list)
    top_skills: List[str] = field(default_factory=list)
    top_technologies: List[str] = field(default_factory=list)
    leadership_indicators: List[str] = field(default_factory=list)
    achievement_density: float = 0.0
    metric_density: float = 0.0
    action_verbs: List[str] = field(default_factory=list)
    writing_quality: Optional[str] = None
    section_completeness: float = 1.0
    resume_strengths: List[str] = field(default_factory=list)
    resume_weaknesses: List[str] = field(default_factory=list)
    career_highlights: List[str] = field(default_factory=list)
