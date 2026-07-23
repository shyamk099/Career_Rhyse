"""
Career Analysis Model.
"""

from dataclasses import dataclass, field
from typing import List, Optional

@dataclass
class Career:
    career_level: Optional[str] = None
    years_experience: float = 0.0
    companies: int = 0
    promotions: int = 0
    employment_gaps: List[str] = field(default_factory=list)
    average_tenure: float = 0.0
    career_growth: Optional[str] = None
    industry: Optional[str] = None
    domain: Optional[str] = None
    leadership_score: float = 0.0
    stability_score: float = 0.0
