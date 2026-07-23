"""
Certification Intelligence Dataclasses for Phase 5.6 Engine.
"""

from dataclasses import dataclass, field, asdict
from typing import List, Dict, Any, Optional
from .extraction import BaseExtractedEntity, ExtractionMetadata

@dataclass
class CertificationCandidate:
    """Intermediate candidate representation before validation."""
    candidate_id: str
    section: str
    start_block_id: str
    end_block_id: str
    page_numbers: List[int] = field(default_factory=list)
    raw_text: str = ""
    confidence: float = 1.0

@dataclass
class SkillReference:
    """Cross-reference link to canonical skill object in Skills Intelligence."""
    skill_id: str
    skill_name: str

@dataclass
class CertificationEntry:
    """Validated certification entry record."""
    certification_id: str
    certification_name: Optional[BaseExtractedEntity] = None
    normalized_name: str = ""
    issuing_organization: Optional[BaseExtractedEntity] = None
    certification_category: Optional[BaseExtractedEntity] = None
    credential_id: Optional[BaseExtractedEntity] = None
    issue_date: Optional[BaseExtractedEntity] = None
    expiry_date: Optional[BaseExtractedEntity] = None
    never_expires: bool = True
    verification_url: Optional[BaseExtractedEntity] = None
    skills: List[SkillReference] = field(default_factory=list)
    verification_status: str = "Active"
    confidence: float = 1.0
    metadata: Optional[ExtractionMetadata] = None

    def to_dict(self) -> Dict[str, Any]:
        res = asdict(self)
        res["skills"] = [asdict(s) for s in self.skills]
        if self.metadata:
            res["metadata"] = asdict(self.metadata)
        return res

# Backwards compatibility alias
Certification = CertificationEntry

@dataclass
class CertificationProfile:
    """Aggregated CertificationProfile metrics."""
    total_certifications: int = 0
    active_certifications: int = 0
    expired_certifications: int = 0
    cloud_certifications: int = 0
    ai_certifications: int = 0
    providers: List[str] = field(default_factory=list)
    certification_categories: List[str] = field(default_factory=list)
    most_common_provider: Optional[str] = None

@dataclass
class CertificationIntelligence:
    """Master Container for Certification Intelligence."""
    certifications: List[CertificationEntry] = field(default_factory=list)
    certification_profile: CertificationProfile = field(default_factory=CertificationProfile)
    overall_confidence: float = 1.0

    def to_dict(self) -> Dict[str, Any]:
        res = asdict(self)
        res["certifications"] = [c.to_dict() if hasattr(c, "to_dict") else c for c in self.certifications]
        res["certification_profile"] = asdict(self.certification_profile)
        return res
