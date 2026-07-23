"""
Skill Model.
"""

from dataclasses import dataclass, field
from typing import List, Optional

@dataclass
class Skill:
    skill_id: Optional[str] = None
    name: Optional[str] = None
    category: Optional[str] = None
    subcategory: Optional[str] = None
    proficiency: Optional[str] = None
    years: Optional[float] = None
    occurrences: int = 0
    source_sections: List[str] = field(default_factory=list)
    evidence: List[str] = field(default_factory=list)
    confidence: float = 1.0
