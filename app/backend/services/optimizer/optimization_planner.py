"""
optimization_planner.py

The Intelligence Brain of the ATS Resume Optimizer.

Responsibilities
----------------
1. Rank optimization opportunities.
2. Predict ATS score gain.
3. Estimate confidence.
4. Estimate rewrite complexity.
5. Prioritize rewrite order.
6. Produce deterministic optimization plan.

Author:
Antigravity ATS Engine V3
"""

from __future__ import annotations

from dataclasses import dataclass, field, asdict
from enum import Enum
from typing import List, Dict, Optional
import logging

logger = logging.getLogger(__name__)


# ==========================================================
# ENUMS
# ==========================================================

class Priority(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class Complexity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class Section(str, Enum):
    SUMMARY = "summary"
    SKILLS = "skills"
    EXPERIENCE = "experience"
    PROJECTS = "projects"
    EDUCATION = "education"
    CERTIFICATIONS = "certifications"
    FORMATTING = "formatting"


# ==========================================================
# DATA MODELS
# ==========================================================

@dataclass
class OptimizationTask:

    section: Section

    signal_type: str

    instruction: str

    target_keyword: Optional[str] = None

    estimated_gain: float = 0.0

    confidence: float = 0.0

    complexity: Complexity = Complexity.MEDIUM

    evidence_bullet: Optional[int] = None

    metadata: Dict = field(default_factory=dict)


@dataclass
class SectionPlan:

    section: Section

    priority: Priority

    estimated_gain: float

    confidence: float

    rewrite_complexity: Complexity

    tasks: List[OptimizationTask] = field(default_factory=list)


@dataclass
class OptimizationPlan:

    total_estimated_gain: float

    expected_final_score: float

    sections: List[SectionPlan]

    planner_notes: List[str]

    stop_after_section: Optional[str] = None

    def to_dict(self):

        return asdict(self)


# ==========================================================
# GAIN TABLE
# ==========================================================

DEFAULT_SIGNAL_GAIN = {

    "REPHRASE": 2.5,

    "STRENGTHEN_BULLET": 2.0,

    "TITLE_ALIGNMENT": 1.5,

    "SUMMARY_ENRICHMENT": 1.0,

    "STRUCTURAL_FIX": 3.5,

    "GAP_FLAG": 0.0,
}


SECTION_GAIN_MULTIPLIER = {

    Section.SUMMARY: 1.2,

    Section.SKILLS: 1.4,

    Section.EXPERIENCE: 1.6,

    Section.PROJECTS: 1.1,

    Section.EDUCATION: 0.5,

    Section.CERTIFICATIONS: 0.5,

    Section.FORMATTING: 1.3,
}


# ==========================================================
# MAIN PLANNER
# ==========================================================

class OptimizationPlanner:

    """
    Converts optimization signals into a deterministic execution plan.
    """

    def __init__(
        self,
        current_score: float,
        target_score: float = 90,
    ):

        self.current_score = current_score

        self.target_score = target_score

        self.score_gap = max(0.0, target_score - current_score)

    # ------------------------------------------------------

    def build_plan(
        self,
        signals: List[dict],
    ) -> OptimizationPlan:

        logger.info(
            "Building optimization plan for %s signals",
            len(signals),
        )

        grouped = self._group_by_section(signals)

        section_plans = []

        total_gain = 0.0

        notes = []

        for section, section_signals in grouped.items():

            plan = self._build_section_plan(
                section,
                section_signals,
            )

            section_plans.append(plan)

            total_gain += plan.estimated_gain

        section_plans.sort(
            key=lambda x: x.estimated_gain,
            reverse=True,
        )

        predicted = min(
            100,
            self.current_score + total_gain,
        )

        if predicted >= self.target_score:

            notes.append(
                "Predicted score reaches target."
            )

        else:

            notes.append(
                "Multiple optimization iterations may be required."
            )

        stop_after = None

        cumulative = self.current_score

        for plan in section_plans:

            cumulative += plan.estimated_gain

            if cumulative >= self.target_score:

                stop_after = plan.section.value

                break

        return OptimizationPlan(

            total_estimated_gain=round(total_gain, 2),

            expected_final_score=round(predicted, 2),

            sections=section_plans,

            planner_notes=notes,

            stop_after_section=stop_after,
        )

    # ------------------------------------------------------

    def _group_by_section(
        self,
        signals: List[dict],
    ) -> Dict[Section, List[dict]]:

        groups = {
            Section.SUMMARY: [],
            Section.SKILLS: [],
            Section.EXPERIENCE: [],
            Section.PROJECTS: [],
            Section.EDUCATION: [],
            Section.CERTIFICATIONS: [],
            Section.FORMATTING: [],
        }

        for signal in signals:

            signal_type = signal.get("type", "")

            if signal_type == "SUMMARY_ENRICHMENT":

                groups[Section.SUMMARY].append(signal)

            elif signal_type == "TITLE_ALIGNMENT":

                groups[Section.SUMMARY].append(signal)

            elif signal_type == "STRUCTURAL_FIX":

                groups[Section.FORMATTING].append(signal)

            elif signal_type == "STRENGTHEN_BULLET":

                groups[Section.EXPERIENCE].append(signal)

            elif signal_type == "REPHRASE":

                groups[Section.EXPERIENCE].append(signal)

            elif signal_type == "GAP_FLAG":

                groups[Section.SKILLS].append(signal)

        return groups

            # ------------------------------------------------------

    def _build_section_plan(
        self,
        section: Section,
        signals: List[dict],
    ) -> SectionPlan:

        tasks: List[OptimizationTask] = []

        total_gain = 0.0

        confidences = []

        max_complexity = Complexity.LOW

        for signal in signals:

            gain = self._estimate_gain(signal)

            confidence = self._estimate_confidence(signal)

            complexity = self._estimate_complexity(signal)

            task = OptimizationTask(

                section=section,

                signal_type=signal.get("type", ""),

                instruction=signal.get("instruction", ""),

                target_keyword=signal.get("target_keyword"),

                estimated_gain=gain,

                confidence=confidence,

                complexity=complexity,

                evidence_bullet=signal.get("evidence_bullet_id"),

                metadata=signal,
            )

            tasks.append(task)

            total_gain += gain

            confidences.append(confidence)

            if complexity == Complexity.HIGH:
                max_complexity = Complexity.HIGH

            elif (
                complexity == Complexity.MEDIUM
                and max_complexity != Complexity.HIGH
            ):
                max_complexity = Complexity.MEDIUM

        avg_confidence = (
            sum(confidences) / len(confidences)
            if confidences
            else 0.0
        )

        priority = self._calculate_priority(
            total_gain,
            avg_confidence,
            section,
        )

        return SectionPlan(

            section=section,

            priority=priority,

            estimated_gain=round(total_gain, 2),

            confidence=round(avg_confidence, 2),

            rewrite_complexity=max_complexity,

            tasks=tasks,
        )

    # ------------------------------------------------------

    def _estimate_gain(
        self,
        signal: dict,
    ) -> float:

        signal_type = signal.get("type", "")

        base_gain = DEFAULT_SIGNAL_GAIN.get(
            signal_type,
            1.0,
        )

        section = self._infer_section(signal)

        multiplier = SECTION_GAIN_MULTIPLIER.get(
            section,
            1.0,
        )

        confidence_bonus = 0

        if signal.get("confidence") == "high":
            confidence_bonus = 0.6

        elif signal.get("confidence") == "medium":
            confidence_bonus = 0.3

        return round(
            (base_gain * multiplier) + confidence_bonus,
            2,
        )

    # ------------------------------------------------------

    def _estimate_confidence(
        self,
        signal: dict,
    ) -> float:

        signal_type = signal.get("type")

        if signal_type == "REPHRASE":
            return 0.95

        if signal_type == "STRENGTHEN_BULLET":
            return 0.92

        if signal_type == "STRUCTURAL_FIX":
            return 0.99

        if signal_type == "SUMMARY_ENRICHMENT":
            return 0.80

        if signal_type == "TITLE_ALIGNMENT":
            return 0.72

        if signal_type == "GAP_FLAG":
            return 1.00

        return 0.70

    # ------------------------------------------------------

    def _estimate_complexity(
        self,
        signal: dict,
    ) -> Complexity:

        signal_type = signal.get("type")

        if signal_type == "STRUCTURAL_FIX":
            return Complexity.LOW

        if signal_type == "SUMMARY_ENRICHMENT":
            return Complexity.LOW

        if signal_type == "TITLE_ALIGNMENT":
            return Complexity.MEDIUM

        if signal_type == "REPHRASE":
            return Complexity.MEDIUM

        if signal_type == "STRENGTHEN_BULLET":
            return Complexity.HIGH

        if signal_type == "GAP_FLAG":
            return Complexity.LOW

        return Complexity.MEDIUM

    # ------------------------------------------------------

    def _calculate_priority(
        self,
        gain: float,
        confidence: float,
        section: Section,
    ) -> Priority:

        weighted = gain * confidence

        if section == Section.EXPERIENCE:
            weighted *= 1.20

        elif section == Section.SKILLS:
            weighted *= 1.10

        elif section == Section.SUMMARY:
            weighted *= 1.05

        if weighted >= 10:
            return Priority.CRITICAL

        if weighted >= 6:
            return Priority.HIGH

        if weighted >= 3:
            return Priority.MEDIUM

        return Priority.LOW

    # ------------------------------------------------------

    def _infer_section(
        self,
        signal: dict,
    ) -> Section:

        signal_type = signal.get("type", "")

        if signal_type in (
            "SUMMARY_ENRICHMENT",
            "TITLE_ALIGNMENT",
        ):
            return Section.SUMMARY

        if signal_type == "STRUCTURAL_FIX":
            return Section.FORMATTING

        if signal_type in (
            "REPHRASE",
            "STRENGTHEN_BULLET",
        ):
            return Section.EXPERIENCE

        if signal_type == "GAP_FLAG":
            return Section.SKILLS

        return Section.EXPERIENCE

    # ------------------------------------------------------

    def explain_plan(
        self,
        plan: OptimizationPlan,
    ) -> List[str]:

        explanations = []

        explanations.append(
            f"Current Score : {self.current_score}"
        )

        explanations.append(
            f"Target Score : {self.target_score}"
        )

        explanations.append(
            f"Estimated Gain : +{plan.total_estimated_gain}"
        )

        explanations.append(
            f"Predicted Final Score : {plan.expected_final_score}"
        )

        explanations.append("")

        explanations.append("Optimization Order")

        for index, section in enumerate(plan.sections, start=1):

            explanations.append(

                f"{index}. "

                f"{section.section.value.upper()} "

                f"[Priority={section.priority.value}] "

                f"[Gain=+{section.estimated_gain}] "

                f"[Confidence={section.confidence}]"

            )

        return explanations

    # ------------------------------------------------------

    def export_json(
        self,
        plan: OptimizationPlan,
    ) -> Dict:

        return {

            "current_score": self.current_score,

            "target_score": self.target_score,

            "expected_score": plan.expected_final_score,

            "total_gain": plan.total_estimated_gain,

            "planner_notes": plan.planner_notes,

            "stop_after_section": plan.stop_after_section,

            "sections": [

                {

                    "section": s.section.value,

                    "priority": s.priority.value,

                    "estimated_gain": s.estimated_gain,

                    "confidence": s.confidence,

                    "rewrite_complexity": s.rewrite_complexity.value,

                    "tasks": [

                        {

                            "signal": t.signal_type,

                            "keyword": t.target_keyword,

                            "instruction": t.instruction,

                            "gain": t.estimated_gain,

                            "confidence": t.confidence,

                        }

                        for t in s.tasks

                    ]

                }

                for s in plan.sections

            ]

        }