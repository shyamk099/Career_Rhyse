"""
Skills Intelligence Dataclasses for Phase 5.4 Engine.
"""

from dataclasses import dataclass, field, asdict
from typing import List, Dict, Any, Optional
from .extraction import BaseExtractedEntity, ExtractionMetadata

@dataclass
class SkillCandidate:
    """Intermediate candidate representation before validation."""
    candidate_id: str
    raw_value: str
    section: str
    source_text: str = ""
    confidence: float = 1.0

@dataclass
class SkillEntry:
    """Validated, classified, and normalized skill record."""
    skill_id: str
    skill_name: str
    normalized_skill: str
    category: str = "Tools"
    subcategory: Optional[str] = None
    aliases: List[str] = field(default_factory=list)
    proficiency: str = "Intermediate"
    inferred_years: Optional[float] = None
    mentioned_count: int = 1
    confidence: float = 1.0
    source_locations: List[str] = field(default_factory=list)
    metadata: Optional[ExtractionMetadata] = None

    def to_dict(self) -> Dict[str, Any]:
        res = asdict(self)
        if self.metadata:
            res["metadata"] = asdict(self.metadata)
        return res

@dataclass
class SkillProfile:
    """Aggregated SkillProfile metrics."""
    total_skills: int = 0
    technical_skills: int = 0
    soft_skills: int = 0
    cloud_skills: int = 0
    programming_languages: List[str] = field(default_factory=list)
    frameworks: List[str] = field(default_factory=list)
    databases: List[str] = field(default_factory=list)
    tools: List[str] = field(default_factory=list)
    top_skills: List[str] = field(default_factory=list)
    primary_domain: Optional[str] = None

@dataclass
class SkillsIntelligence:
    """Master Container for Skills Intelligence."""
    skills: List[SkillEntry] = field(default_factory=list)
    skill_profile: SkillProfile = field(default_factory=SkillProfile)
    overall_confidence: float = 1.0

    def to_dict(self) -> Dict[str, Any]:
        res = asdict(self)
        res["skills"] = [s.to_dict() if hasattr(s, "to_dict") else s for s in self.skills]
        res["skill_profile"] = asdict(self.skill_profile)
        return res
