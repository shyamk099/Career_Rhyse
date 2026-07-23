"""
Education Intelligence Dataclasses for Phase 5.3 Engine.
"""

from dataclasses import dataclass, field, asdict
from typing import List, Dict, Any, Optional
from .extraction import BaseExtractedEntity
from .contact import Location

@dataclass
class EducationCandidate:
    """Intermediate candidate representation before validation."""
    candidate_id: str
    start_block_id: str
    end_block_id: str
    page_numbers: List[int] = field(default_factory=list)
    raw_text: str = ""
    confidence: float = 1.0

@dataclass
class GradeInfo:
    """Parsed grade, CGPA, percentage, and scale."""
    grade_value: str = ""
    grade_scale: Optional[str] = None
    normalized_percentage: Optional[float] = None

@dataclass
class EducationEntry:
    """Validated education entry record."""
    education_id: str
    institution: Optional[BaseExtractedEntity] = None
    degree: Optional[BaseExtractedEntity] = None
    specialization: Optional[BaseExtractedEntity] = None
    education_type: Optional[BaseExtractedEntity] = None
    location: Optional[Location] = None
    start_date: Optional[BaseExtractedEntity] = None
    end_date: Optional[BaseExtractedEntity] = None
    is_current: bool = False
    duration_months: int = 0
    grade: Optional[GradeInfo] = None
    honors: List[BaseExtractedEntity] = field(default_factory=list)
    achievements: List[str] = field(default_factory=list)
    raw_text: str = ""
    confidence: float = 1.0

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

# Backwards compatibility alias
Education = EducationEntry

@dataclass
class EducationTimeline:
    """Normalized Education Timeline metrics."""
    entries: List[Dict[str, Any]] = field(default_factory=list)
    highest_degree: Optional[str] = None
    latest_education: Optional[str] = None
    earliest_education: Optional[str] = None
    total_education_duration_months: int = 0
    current_education: Optional[str] = None

@dataclass
class EducationIntelligence:
    """Master Container for Education Intelligence."""
    education_entries: List[EducationEntry] = field(default_factory=list)
    timeline: EducationTimeline = field(default_factory=EducationTimeline)
    overall_confidence: float = 1.0

    def to_dict(self) -> Dict[str, Any]:
        res = asdict(self)
        res["education_entries"] = [e.to_dict() if hasattr(e, "to_dict") else e for e in self.education_entries]
        res["timeline"] = asdict(self.timeline)
        return res
