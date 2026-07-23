"""
Project Intelligence Dataclasses for Phase 5.5 Engine.
"""

from dataclasses import dataclass, field, asdict
from typing import List, Dict, Any, Optional
from .extraction import BaseExtractedEntity, ExtractionMetadata

@dataclass
class ProjectCandidate:
    """Intermediate candidate representation before validation."""
    candidate_id: str
    section: str
    start_block_id: str
    end_block_id: str
    page_numbers: List[int] = field(default_factory=list)
    raw_text: str = ""
    confidence: float = 1.0

@dataclass
class ProjectEntry:
    """Validated project entry record."""
    project_id: str
    project_name: Optional[BaseExtractedEntity] = None
    normalized_name: str = ""
    project_type: Optional[BaseExtractedEntity] = None
    domain: Optional[BaseExtractedEntity] = None
    organization: Optional[BaseExtractedEntity] = None
    role: Optional[BaseExtractedEntity] = None
    description: str = ""
    technologies: List[BaseExtractedEntity] = field(default_factory=list)
    start_date: Optional[BaseExtractedEntity] = None
    end_date: Optional[BaseExtractedEntity] = None
    duration_months: int = 0
    is_current: bool = False
    github_url: Optional[BaseExtractedEntity] = None
    live_url: Optional[BaseExtractedEntity] = None
    documentation_url: Optional[BaseExtractedEntity] = None
    responsibilities: List[str] = field(default_factory=list)
    achievements: List[str] = field(default_factory=list)
    confidence: float = 1.0
    metadata: Optional[ExtractionMetadata] = None

    def to_dict(self) -> Dict[str, Any]:
        res = asdict(self)
        if self.metadata:
            res["metadata"] = asdict(self.metadata)
        return res

# Backwards compatibility alias
Project = ProjectEntry

@dataclass
class ProjectTimeline:
    """Normalized Project Timeline metrics."""
    entries: List[Dict[str, Any]] = field(default_factory=list)
    total_projects: int = 0
    professional_projects: int = 0
    academic_projects: int = 0
    personal_projects: int = 0
    current_projects: int = 0
    earliest_project: Optional[str] = None
    latest_project: Optional[str] = None

@dataclass
class ProjectProfile:
    """Aggregated ProjectProfile metrics."""
    total_projects: int = 0
    domains: List[str] = field(default_factory=list)
    technologies: List[str] = field(default_factory=list)
    project_types: List[str] = field(default_factory=list)
    most_used_technologies: List[str] = field(default_factory=list)
    primary_project_domain: Optional[str] = None
    github_projects: int = 0
    open_source_projects: int = 0

@dataclass
class ProjectIntelligence:
    """Master Container for Project Intelligence."""
    projects: List[ProjectEntry] = field(default_factory=list)
    timeline: ProjectTimeline = field(default_factory=ProjectTimeline)
    project_profile: ProjectProfile = field(default_factory=ProjectProfile)
    overall_confidence: float = 1.0

    def to_dict(self) -> Dict[str, Any]:
        res = asdict(self)
        res["projects"] = [p.to_dict() if hasattr(p, "to_dict") else p for p in self.projects]
        res["timeline"] = asdict(self.timeline)
        res["project_profile"] = asdict(self.project_profile)
        return res
