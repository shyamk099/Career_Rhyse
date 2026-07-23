"""
Canonical Resume Model representation.
"""

from dataclasses import dataclass, field, asdict
from typing import List, Dict, Any
from .metadata import ResumeMetadata
from .candidate import Candidate
from .summary import Summary
from .experience import Experience
from .education import Education
from .project import Project
from .skill import Skill
from .certification import Certification
from .auxiliary import Achievement, Language, Publication, Award
from .career import Career
from .intelligence import ResumeIntelligence
from .ats_metadata import ATSMetadata
from .confidence import Confidence
from .parser_metadata import ParserMetadata

@dataclass
class Resume:
    metadata: ResumeMetadata = field(default_factory=ResumeMetadata)
    candidate: Candidate = field(default_factory=Candidate)
    summary: Summary = field(default_factory=Summary)
    experience: List[Experience] = field(default_factory=list)
    education: List[Education] = field(default_factory=list)
    projects: List[Project] = field(default_factory=list)
    skills: List[Skill] = field(default_factory=list)
    certifications: List[Certification] = field(default_factory=list)
    achievements: List[Achievement] = field(default_factory=list)
    languages: List[Language] = field(default_factory=list)
    publications: List[Publication] = field(default_factory=list)
    awards: List[Award] = field(default_factory=list)
    career: Career = field(default_factory=Career)
    resume_intelligence: ResumeIntelligence = field(default_factory=ResumeIntelligence)
    ats_metadata: ATSMetadata = field(default_factory=ATSMetadata)
    confidence: Confidence = field(default_factory=Confidence)
    parser_metadata: ParserMetadata = field(default_factory=ParserMetadata)

    def to_dict(self) -> Dict[str, Any]:
        """Converts Resume dataclass structure into canonical dict/JSON format."""
        return asdict(self)
