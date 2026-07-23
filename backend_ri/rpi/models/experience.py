"""
Experience Candidate and Experience Timeline Dataclasses for Phase 5.2.
"""

from dataclasses import dataclass, field, asdict
from typing import List, Dict, Any, Optional
from .extraction import BaseExtractedEntity
from .contact import Location

@dataclass
class ExperienceCandidate:
    """Intermediate candidate representation before validation."""
    candidate_id: str
    start_block_id: str
    end_block_id: str
    page_numbers: List[int] = field(default_factory=list)
    raw_text: str = ""
    confidence: float = 1.0

@dataclass
class ExperienceTimeline:
    """Normalized Experience Timeline metadata."""
    total_experience_months: int = 0
    total_experience_text: str = ""
    current_company: Optional[str] = None
    career_gaps: List[Dict[str, Any]] = field(default_factory=list)
    overlapping_jobs: List[Dict[str, Any]] = field(default_factory=list)

@dataclass
class ExperienceEntry:
    """Represents a validated work experience record."""
    experience_id: str
    company: Optional[BaseExtractedEntity] = None
    designation: Optional[BaseExtractedEntity] = None
    employment_type: Optional[BaseExtractedEntity] = None
    location: Optional[Location] = None
    start_date: Optional[BaseExtractedEntity] = None
    end_date: Optional[BaseExtractedEntity] = None
    is_current: bool = False
    duration_months: int = 0
    duration_text: str = ""
    technologies: List[BaseExtractedEntity] = field(default_factory=list)
    responsibilities: List[str] = field(default_factory=list)
    achievements: List[str] = field(default_factory=list)
    raw_text: str = ""
    confidence: float = 1.0

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

# Backwards compatibility alias
Experience = ExperienceEntry

@dataclass
class ExperienceIntelligence:
    """Master Container for Experience Intelligence."""
    experiences: List[ExperienceEntry] = field(default_factory=list)
    timeline: ExperienceTimeline = field(default_factory=ExperienceTimeline)
    total_experience_months: int = 0
    total_experience_text: str = ""
    overall_confidence: float = 1.0

    def to_dict(self) -> Dict[str, Any]:
        res = asdict(self)
        res["experiences"] = [e.to_dict() if hasattr(e, "to_dict") else e for e in self.experiences]
        res["timeline"] = asdict(self.timeline)
        return res
