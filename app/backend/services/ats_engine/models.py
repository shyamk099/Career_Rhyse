"""
models.py

Enterprise models for Antigravity ATS Engine V3.

These models are shared across:

- ATS Scorer
- Optimization Engine
- Truth Validator
- Diff Engine
- Explainability
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Dict
from typing import List
from typing import Optional


# ==========================================================
# ENUMS
# ==========================================================

class ResumeSection(str, Enum):
    SUMMARY = "summary"
    SKILLS = "skills"
    EXPERIENCE = "experience"
    PROJECTS = "projects"
    EDUCATION = "education"
    CERTIFICATIONS = "certifications"
    ACHIEVEMENTS = "achievements"


class SignalType(str, Enum):
    ADD = "ADD"
    REPHRASE = "REPHRASE"
    STRENGTHEN = "STRENGTHEN"
    REMOVE = "REMOVE"
    GAP_FLAG = "GAP_FLAG"
    STRUCTURAL_FIX = "STRUCTURAL_FIX"


class Priority(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class ValidationStatus(str, Enum):
    VALID = "valid"
    WARNING = "warning"
    BLOCKED = "blocked"


# ==========================================================
# KEYWORD
# ==========================================================

@dataclass
class Keyword:

    keyword: str

    jd_frequency: int

    resume_frequency: int

    importance: float

    priority: Priority

    matched: bool

    sections: List[str] = field(default_factory=list)

    semantic_matches: List[str] = field(default_factory=list)


# ==========================================================
# EVIDENCE
# ==========================================================

@dataclass
class Evidence:

    section: ResumeSection

    bullet_index: Optional[int]

    text: str

    confidence: float

    score: float

    matched_terms: List[str] = field(default_factory=list)


# ==========================================================
# SIGNAL
# ==========================================================

@dataclass
class OptimizationSignal:

    id: str

    signal_type: SignalType

    priority: Priority

    section: ResumeSection

    title: str

    description: str

    recommendation: str

    target_keyword: Optional[str] = None

    estimated_gain: float = 0.0

    confidence: float = 0.0

    evidence: Optional[Evidence] = None

    metadata: Dict = field(default_factory=dict)


# ==========================================================
# ATS SCORE
# ==========================================================

@dataclass
class ATSScore:

    overall_score: float

    keyword_score: float

    formatting_score: float

    semantic_score: float

    experience_score: float

    education_score: float

    projects_score: float

    readability_score: float

    missing_keywords: List[str] = field(default_factory=list)


# ==========================================================
# OPTIMIZATION PLAN
# ==========================================================

@dataclass
class SectionPlan:

    section: ResumeSection

    priority: Priority

    estimated_gain: float

    confidence: float

    signals: List[OptimizationSignal] = field(default_factory=list)


@dataclass
class OptimizationPlan:

    current_score: float

    target_score: float

    predicted_score: float

    total_gain: float

    sections: List[SectionPlan] = field(default_factory=list)

    planner_notes: List[str] = field(default_factory=list)


# ==========================================================
# VALIDATION
# ==========================================================

@dataclass
class ValidationIssue:

    status: ValidationStatus

    section: ResumeSection

    message: str

    recommendation: str


@dataclass
class TruthValidationResult:

    passed: bool

    issues: List[ValidationIssue] = field(default_factory=list)


# ==========================================================
# DIFF
# ==========================================================

@dataclass
class SectionDiff:

    section: ResumeSection

    added: List[str] = field(default_factory=list)

    removed: List[str] = field(default_factory=list)

    modified: List[str] = field(default_factory=list)


@dataclass
class ResumeDiff:

    keyword_delta: int

    score_delta: float

    section_diffs: List[SectionDiff] = field(default_factory=list)


# ==========================================================
# FINAL RESULT
# ==========================================================

@dataclass
class OptimizationResult:

    original_score: ATSScore

    optimized_score: ATSScore

    plan: OptimizationPlan

    signals: List[OptimizationSignal]

    validation: TruthValidationResult

    diff: ResumeDiff

    optimized_resume: Optional[str] = None

    generated_at: datetime = field(default_factory=datetime.utcnow)