from typing import Dict, List, Optional

from pydantic import BaseModel, Field


class AnalyzeRequest(BaseModel):
    job_description: Optional[str] = ""
    job_description_url: Optional[str] = ""


class SkillGap(BaseModel):
    skill: str
    priority: str  # "high", "medium", "low"
    reason: str
    how_to_learn: Optional[str] = ""
    time_estimate: Optional[str] = ""


class AnalyzeResponse(BaseModel):
    match_score: float
    resume_text: str
    job_description_text: str = ""
    job_description_source: str = "text"
    job_description_source_label: str = ""
    parsed_skills: List[str] = Field(default_factory=list)
    parsed_experience: List[str] = Field(default_factory=list)
    jd_required_skills: List[str] = Field(default_factory=list)
    jd_seniority: str
    skill_gaps: List[SkillGap] = Field(default_factory=list)
    matched_skills: List[str] = Field(default_factory=list)
    experience_gaps: List[str] = Field(default_factory=list)
    summary: str
    quick_wins: List[str] = Field(default_factory=list)
    blind_spots: List[str] = Field(default_factory=list)
    confidence_score: Dict[str, float | str | Dict[str, float]] | None = None
    ats_score: Dict[str, float] | None = None
    impact_score: Dict[str, object] | None = None
    career_arc: Dict[str, object] | None = None
    jd_parsed: Dict[str, object] | None = None


class OptimizeRequest(BaseModel):
    resume_text: str
    job_description: str


class ResumeExperienceEntry(BaseModel):
    role_title: str = ""
    company: str = ""
    location: str = ""
    date_range: str = ""
    bullets: List[str] = Field(default_factory=list)


class ResumeProjectEntry(BaseModel):
    name: str = ""
    subtitle: str = ""
    bullets: List[str] = Field(default_factory=list)


class ResumeSection(BaseModel):
    title: str = ""
    items: List[str] = Field(default_factory=list)


class DownloadResume(BaseModel):
    full_name: str = ""
    headline: str = ""
    location: str = ""
    email: str = ""
    phone: str = ""
    linkedin: str = ""
    portfolio: str = ""
    summary: str = ""
    core_skills: List[str] = Field(default_factory=list)
    experience: List[ResumeExperienceEntry] = Field(default_factory=list)
    projects: List[ResumeProjectEntry] = Field(default_factory=list)
    education: List[str] = Field(default_factory=list)
    certifications: List[str] = Field(default_factory=list)
    additional_sections: List[ResumeSection] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# ATS v2 — Optimization Signal Layer models
# ---------------------------------------------------------------------------

class OptimizationSignal(BaseModel):
    """A single typed instruction produced by the Optimization Signal Layer."""
    type: str  # REPHRASE | GAP_FLAG | STRENGTHEN_BULLET | TITLE_ALIGNMENT | STRUCTURAL_FIX | SUMMARY_ENRICHMENT
    target_keyword: Optional[str] = None
    bullet_id: Optional[int] = None
    original: Optional[str] = None
    instruction: str
    evidence_bullet_id: Optional[int] = None
    confidence: Optional[str] = None   # "high" | "medium" | "n/a"
    missing_elements: Optional[List[str]] = Field(default_factory=list)
    issue: Optional[str] = None        # used for STRUCTURAL_FIX


class TruthViolation(BaseModel):
    """A single blocking violation found by the Truth Validation Gate."""
    claim: str
    issue: str
    severity: str = "BLOCKING"


class TruthValidationResult(BaseModel):
    status: str = "APPROVED"  # "APPROVED" | "REJECTED"
    violations: List[TruthViolation] = Field(default_factory=list)


class BulletDiff(BaseModel):
    """Before/after record for a single changed bullet."""
    before: str
    after: str
    reason: str


class DiffReport(BaseModel):
    """Explainability report comparing original vs rewritten resume."""
    bullets_changed: List[BulletDiff] = Field(default_factory=list)
    keywords_added: List[str] = Field(default_factory=list)
    keywords_flagged_not_added: List[str] = Field(default_factory=list)
    structural_fixes_applied: List[str] = Field(default_factory=list)
    score_before: float = 0.0
    score_after: float = 0.0
    score_delta: float = 0.0


# ---------------------------------------------------------------------------
# Updated OptimizeResponse — carries v2 contract in addition to v1 fields
# ---------------------------------------------------------------------------

class RemediationPhases(BaseModel):
    phase_1_fundamentals: str
    phase_2_hands_on: str
    phase_3_capstone: str
    phase_4_evidence: str


class RemediationCapstone(BaseModel):
    description: str
    reused_pattern_from: str
    deliverable: str


class RemediationPlan(BaseModel):
    skill: str
    priority_weight: float
    transfer_basis: List[str] = Field(default_factory=list)
    phases: RemediationPhases
    capstone_project: RemediationCapstone
    draft_resume_bullet_after_completion: str


class OptimizeResponse(BaseModel):
    optimized_resume: str
    key_changes: List[str] = Field(default_factory=list)
    ats_score_estimate: int
    download_resume: DownloadResume
    # v2 additions
    score_version: str = "v2.0"
    optimization_signals: List[OptimizationSignal] = Field(default_factory=list)
    diff_report: Optional[DiffReport] = None
    truth_validation: Optional[TruthValidationResult] = None
    iterations_used: int = 1
    remediation_plans: List[RemediationPlan] = Field(default_factory=list)



class InterviewRequest(BaseModel):
    resume_text: str
    job_description: str
    skill_gaps: List[str] = Field(default_factory=list)
    requested_count: int = 18
    exclude_questions: List[str] = Field(default_factory=list)


class InterviewQuestion(BaseModel):
    category: str  # "behavioral", "technical", "situational"
    question: str
    ideal_answer: str
    focus_area: Optional[str] = ""
    difficulty: Optional[str] = "medium"
    coaching_tip: Optional[str] = ""


class InterviewResponse(BaseModel):
    questions: List[InterviewQuestion] = Field(default_factory=list)


class RoadmapRequest(BaseModel):
    skill_gaps: List[str] = Field(default_factory=list)
    current_role: Optional[str] = ""
    target_role: Optional[str] = ""


class RoadmapWeek(BaseModel):
    week: str
    focus: str
    actions: List[str] = Field(default_factory=list)
    resources: List[str] = Field(default_factory=list)


class StudyTopic(BaseModel):
    topic: str
    priority: str = "medium"
    why_it_matters: str = ""
    estimated_time: str = ""
    study_actions: List[str] = Field(default_factory=list)
    practice_task: str = ""
    google_link: str = ""
    youtube_link: str = ""


class RoadmapResponse(BaseModel):
    headline: str = ""
    study_plan: List[StudyTopic] = Field(default_factory=list)
    thirty_day_plan: List[RoadmapWeek] = Field(default_factory=list)
    sixty_day_plan: List[RoadmapWeek] = Field(default_factory=list)
    certifications: List[str] = Field(default_factory=list)
    projects: List[str] = Field(default_factory=list)
