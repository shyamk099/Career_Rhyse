"""
Master Cumulative ResumeDocument Model for RPI Pipeline.
"""

from dataclasses import dataclass, field, asdict
from typing import List, Dict, Any, Optional
from .metadata import ResumeMetadata
from .section import ResumeSection
from .contact import ContactIntelligence
from .experience import ExperienceIntelligence
from .education import EducationIntelligence
from .skills import SkillsIntelligence
from .project import ProjectIntelligence
from .certification import CertificationIntelligence
from .awards import AwardsIntelligence
from .languages import LanguageIntelligence
from .canonical import CanonicalResume

@dataclass
class ResumeDocument:
    """Master single source of truth ResumeDocument continuously enriched across pipeline phases."""
    metadata: ResumeMetadata = field(default_factory=ResumeMetadata)
    document_loading: Optional[Dict[str, Any]] = None
    layout_document: Optional[Dict[str, Any]] = None
    sections: List[ResumeSection] = field(default_factory=list)
    contact_intelligence: Optional[ContactIntelligence] = None
    experience_intelligence: Optional[ExperienceIntelligence] = None
    education_intelligence: Optional[EducationIntelligence] = None
    skills_intelligence: Optional[SkillsIntelligence] = None
    project_intelligence: Optional[ProjectIntelligence] = None
    certification_intelligence: Optional[CertificationIntelligence] = None
    awards_intelligence: Optional[AwardsIntelligence] = None
    language_intelligence: Optional[LanguageIntelligence] = None
    canonical_resume: Optional[CanonicalResume] = None

    def to_dict(self) -> Dict[str, Any]:
        """Serializes master ResumeDocument model into dictionary."""
        res = asdict(self)
        res["sections"] = [s.to_dict() if hasattr(s, "to_dict") else s for s in self.sections]
        if self.contact_intelligence:
            res["contact_intelligence"] = self.contact_intelligence.to_dict()
        if self.experience_intelligence:
            res["experience_intelligence"] = self.experience_intelligence.to_dict()
        if self.education_intelligence:
            res["education_intelligence"] = self.education_intelligence.to_dict()
        if self.skills_intelligence:
            res["skills_intelligence"] = self.skills_intelligence.to_dict()
        if self.project_intelligence:
            res["project_intelligence"] = self.project_intelligence.to_dict()
        if self.certification_intelligence:
            res["certification_intelligence"] = self.certification_intelligence.to_dict()
        if self.awards_intelligence:
            res["awards_intelligence"] = self.awards_intelligence.to_dict()
        if self.language_intelligence:
            res["language_intelligence"] = self.language_intelligence.to_dict()
        if self.canonical_resume:
            res["canonical_resume"] = self.canonical_resume.to_dict()
        return res
