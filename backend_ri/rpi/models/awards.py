"""
Awards Dataclasses for Phase 5.7 Engine.
"""

from dataclasses import dataclass, field, asdict
from typing import List, Dict, Any, Optional
from .extraction import BaseExtractedEntity, ExtractionMetadata

@dataclass
class AwardCandidate:
    """Intermediate candidate boundary representation."""
    candidate_id: str
    section: str
    start_block_id: str
    end_block_id: str
    page_numbers: List[int] = field(default_factory=list)
    raw_text: str = ""
    confidence: float = 1.0

@dataclass
class PublicationEntry:
    """Publication entry representation."""
    title: str = ""
    publisher: Optional[str] = None
    conference: Optional[str] = None
    journal: Optional[str] = None
    year: Optional[str] = None
    doi: Optional[str] = None
    url: Optional[str] = None

@dataclass
class MembershipEntry:
    """Professional membership representation."""
    organization: str = ""
    membership_type: Optional[str] = None
    membership_id: Optional[str] = None
    dates: Optional[str] = None

@dataclass
class VolunteerEntry:
    """Volunteer activity representation."""
    organization: str = ""
    role: Optional[str] = None
    duration: Optional[str] = None
    description: Optional[str] = None

@dataclass
class AwardEntry:
    """Validated Award entry record."""
    award_id: str
    award_name: Optional[BaseExtractedEntity] = None
    issuing_organization: Optional[BaseExtractedEntity] = None
    award_category: Optional[BaseExtractedEntity] = None
    issue_date: Optional[BaseExtractedEntity] = None
    description: str = ""
    confidence: float = 1.0
    metadata: Optional[ExtractionMetadata] = None

    def to_dict(self) -> Dict[str, Any]:
        res = asdict(self)
        if self.metadata:
            res["metadata"] = asdict(self.metadata)
        return res

# Backwards compatibility alias
Award = AwardEntry

@dataclass
class AwardsProfile:
    """Aggregated AwardsProfile metrics."""
    total_awards: int = 0
    academic_awards: int = 0
    professional_awards: int = 0
    competition_awards: int = 0
    latest_award: Optional[str] = None
    organizations: List[str] = field(default_factory=list)

@dataclass
class AwardsIntelligence:
    """Master Container for Awards Intelligence."""
    awards: List[AwardEntry] = field(default_factory=list)
    publications: List[PublicationEntry] = field(default_factory=list)
    memberships: List[MembershipEntry] = field(default_factory=list)
    volunteer_entries: List[VolunteerEntry] = field(default_factory=list)
    awards_profile: AwardsProfile = field(default_factory=AwardsProfile)
    overall_confidence: float = 1.0

    def to_dict(self) -> Dict[str, Any]:
        res = asdict(self)
        res["awards"] = [a.to_dict() if hasattr(a, "to_dict") else a for a in self.awards]
        res["publications"] = [asdict(p) for p in self.publications]
        res["memberships"] = [asdict(m) for m in self.memberships]
        res["volunteer_entries"] = [asdict(v) for v in self.volunteer_entries]
        res["awards_profile"] = asdict(self.awards_profile)
        return res
