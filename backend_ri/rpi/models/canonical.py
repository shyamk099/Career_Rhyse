"""
Canonical Resume Models for Phase 6.

Defines:
  - CandidateProfile
  - CareerProfile
  - ResumeScore
  - CrossReference
  - CanonicalResume
"""

from dataclasses import dataclass, field, asdict
from typing import List, Dict, Any, Optional


@dataclass
class CandidateProfile:
    """Authoritative candidate contact & identity profile."""
    candidate_id: str = ""
    full_name: str = ""
    email: str = ""
    phone: str = ""
    city: Optional[str] = None
    state: Optional[str] = None
    country: Optional[str] = None
    postal_code: Optional[str] = None
    headline: str = ""
    summary: Optional[str] = None
    linkedin_url: Optional[str] = None
    github_url: Optional[str] = None
    portfolio_url: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class CareerProfile:
    """Authoritative career narrative and seniority profile."""
    current_company: Optional[str] = None
    current_designation: Optional[str] = None
    total_experience_months: int = 0
    total_experience_text: str = "No Experience"
    seniority_level: str = "Fresher"
    primary_domain: str = "General Software Engineering"
    secondary_domains: List[str] = field(default_factory=list)
    top_skills: List[Dict[str, Any]] = field(default_factory=list)
    top_technologies: List[str] = field(default_factory=list)
    career_timeline: List[Dict[str, Any]] = field(default_factory=list)
    education_timeline: List[Dict[str, Any]] = field(default_factory=list)
    highest_degree: Optional[str] = None
    career_gaps: List[Dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class ResumeScore:
    """Multi-dimensional resume quality and ATS fitness score."""
    overall_score: int = 0
    contact_completeness: int = 0
    experience_quality: int = 0
    education_quality: int = 0
    skills_density: int = 0
    ats_fitness: int = 0
    readability: int = 0
    scoring_breakdown: Dict[str, Any] = field(default_factory=dict)
    grade: str = "F"
    recommendations: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class CrossReference:
    """Resolved entity cross-reference mapping across intelligence objects."""
    skill_to_experience: Dict[str, List[str]] = field(default_factory=dict)
    skill_to_projects: Dict[str, List[str]] = field(default_factory=dict)
    skill_to_certifications: Dict[str, List[str]] = field(default_factory=dict)
    experience_to_skills: Dict[str, List[str]] = field(default_factory=dict)
    project_to_skills: Dict[str, List[str]] = field(default_factory=dict)
    certification_to_skills: Dict[str, List[str]] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class CanonicalResume:
    """
    Single authoritative canonical resume document.

    Produced by Phase 6 from the enriched ResumeDocument.
    Contains deduplicated, cross-referenced, scored resume intelligence.
    """
    canonical_id: str = ""
    generated_at: str = ""
    schema_version: str = "6.0.0"
    candidate_profile: Optional[CandidateProfile] = None
    career_profile: Optional[CareerProfile] = None
    resume_score: Optional[ResumeScore] = None
    cross_references: Optional[CrossReference] = None
    deduplication_stats: Dict[str, Any] = field(default_factory=dict)
    normalization_stats: Dict[str, Any] = field(default_factory=dict)
    diagnostics: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        res = asdict(self)
        if self.candidate_profile:
            res["candidate_profile"] = self.candidate_profile.to_dict()
        if self.career_profile:
            res["career_profile"] = self.career_profile.to_dict()
        if self.resume_score:
            res["resume_score"] = self.resume_score.to_dict()
        if self.cross_references:
            res["cross_references"] = self.cross_references.to_dict()
        return res
