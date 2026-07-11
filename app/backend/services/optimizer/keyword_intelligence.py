"""
keyword_intelligence.py

Enterprise ATS Keyword Intelligence Engine

Responsibilities
----------------
1. Extract keywords from Job Description.
2. Measure keyword coverage.
3. Compute keyword density.
4. Detect keyword placement.
5. Score keyword importance.
6. Recommend keyword optimization strategy.
"""

from __future__ import annotations

import re

from dataclasses import dataclass, field
from collections import Counter
from typing import Dict, List, Optional

import logging

logger = logging.getLogger(__name__)


# ==========================================================
# MODELS
# ==========================================================

@dataclass
class KeywordAnalysis:

    keyword: str

    jd_frequency: int

    resume_frequency: int

    importance: float

    coverage: float

    density: float

    sections_found: List[str]

    missing_sections: List[str]

    recommendation: str = ""

    priority: str = "MEDIUM"


@dataclass
class KeywordReport:

    overall_keyword_score: float

    coverage_score: float

    density_score: float

    placement_score: float

    critical_keywords: List[KeywordAnalysis] = field(default_factory=list)

    important_keywords: List[KeywordAnalysis] = field(default_factory=list)

    optional_keywords: List[KeywordAnalysis] = field(default_factory=list)


# ==========================================================
# ENGINE
# ==========================================================

class KeywordIntelligence:

    def __init__(

        self,

        resume_text: str,

        job_description: str,

        resume_sections: Optional[Dict[str, str]] = None,

    ):

        self.resume = resume_text.lower()

        self.jd = job_description.lower()

        self.resume_sections = resume_sections or {}

    # --------------------------------------------------

    def analyze(

        self,

        jd_keywords: List[str],

    ) -> KeywordReport:

        logger.info(

            "Running Keyword Intelligence"

        )

        analyses = []

        for keyword in jd_keywords:

            analyses.append(

                self._analyze_keyword(

                    keyword

                )

            )

        critical = []

        important = []

        optional = []

        for item in analyses:

            if item.priority == "CRITICAL":

                critical.append(item)

            elif item.priority == "HIGH":

                important.append(item)

            else:

                optional.append(item)

        coverage_score = self._coverage_score(

            analyses

        )

        density_score = self._density_score(

            analyses

        )

        placement_score = self._placement_score(

            analyses

        )

        overall = (

            coverage_score * 0.45 +

            density_score * 0.30 +

            placement_score * 0.25

        )

        return KeywordReport(

            overall_keyword_score=round(overall,2),

            coverage_score=round(coverage_score,2),

            density_score=round(density_score,2),

            placement_score=round(placement_score,2),

            critical_keywords=critical,

            important_keywords=important,

            optional_keywords=optional,

        )

    # --------------------------------------------------

    def _analyze_keyword(

        self,

        keyword:str,

    )->KeywordAnalysis:

        jd_count = len(

            re.findall(

                r"\b"+re.escape(keyword.lower())+r"\b",

                self.jd

            )

        )

        resume_count = len(

            re.findall(

                r"\b"+re.escape(keyword.lower())+r"\b",

                self.resume

            )

        )

        importance = self._importance(

            jd_count

        )

        density = self._density(

            resume_count

        )

        sections_found=[]

        missing=[]

        for section,text in self.resume_sections.items():

            if keyword.lower() in text.lower():

                sections_found.append(section)

        expected_sections=[

            "summary",

            "skills",

            "experience",

        ]

        for s in expected_sections:

            if s not in sections_found:

                missing.append(s)

        coverage=100 if resume_count else 0

        recommendation=self._recommend(

            keyword,

            resume_count,

            missing,

        )

        priority=self._priority(

            jd_count,

            resume_count,

        )

        return KeywordAnalysis(

            keyword=keyword,

            jd_frequency=jd_count,

            resume_frequency=resume_count,

            importance=importance,

            coverage=coverage,

            density=density,

            sections_found=sections_found,

            missing_sections=missing,

            recommendation=recommendation,

            priority=priority,

        )

            # --------------------------------------------------

    def _coverage_score(
        self,
        analyses: List[KeywordAnalysis],
    ) -> float:

        if not analyses:
            return 0

        covered = sum(
            1
            for item in analyses
            if item.resume_frequency > 0
        )

        return (covered / len(analyses)) * 100

    # --------------------------------------------------

    def _density_score(
        self,
        analyses: List[KeywordAnalysis],
    ) -> float:

        if not analyses:
            return 0

        total = sum(
            item.density
            for item in analyses
        )

        return total / len(analyses)

    # --------------------------------------------------

    def _placement_score(
        self,
        analyses: List[KeywordAnalysis],
    ) -> float:

        score = 0

        for item in analyses:

            if "summary" in item.sections_found:
                score += 30

            if "skills" in item.sections_found:
                score += 40

            if "experience" in item.sections_found:
                score += 30

        maximum = max(len(analyses), 1) * 100

        return (score / maximum) * 100

    # --------------------------------------------------

    def _importance(
        self,
        jd_frequency: int,
    ) -> float:

        if jd_frequency >= 10:
            return 1.00

        if jd_frequency >= 6:
            return 0.90

        if jd_frequency >= 4:
            return 0.80

        if jd_frequency >= 2:
            return 0.65

        return 0.50

    # --------------------------------------------------

    def _density(
        self,
        resume_frequency: int,
    ) -> float:

        if resume_frequency >= 5:
            return 100

        if resume_frequency == 4:
            return 90

        if resume_frequency == 3:
            return 75

        if resume_frequency == 2:
            return 60

        if resume_frequency == 1:
            return 40

        return 0

    # --------------------------------------------------

    def _recommend(
        self,
        keyword: str,
        resume_frequency: int,
        missing_sections: List[str],
    ) -> str:

        if resume_frequency == 0:

            return (
                f"No evidence found for '{keyword}'. "
                "If supported by candidate evidence, surface it naturally."
            )

        if resume_frequency == 1:

            return (
                f"'{keyword}' appears only once. "
                "Increase visibility in the highest-value section."
            )

        if missing_sections:

            return (
                f"Consider mentioning '{keyword}' in "
                + ", ".join(missing_sections)
            )

        return "Keyword placement is good."

    # --------------------------------------------------

    def _priority(
        self,
        jd_count: int,
        resume_count: int,
    ) -> str:

        if jd_count >= 8 and resume_count == 0:
            return "CRITICAL"

        if jd_count >= 5 and resume_count <= 1:
            return "HIGH"

        if jd_count >= 2:
            return "MEDIUM"

        return "LOW"

    # --------------------------------------------------

    def top_missing_keywords(
        self,
        report: KeywordReport,
        limit: int = 10,
    ) -> List[KeywordAnalysis]:

        items = (
            report.critical_keywords
            + report.important_keywords
            + report.optional_keywords
        )

        items = sorted(
            items,
            key=lambda x: (
                x.importance,
                -x.resume_frequency,
            ),
            reverse=True,
        )

        return [
            i
            for i in items
            if i.resume_frequency == 0
        ][:limit]

    # --------------------------------------------------

    def keyword_gain_prediction(
        self,
        report: KeywordReport,
    ) -> Dict[str, float]:

        prediction = {}

        for item in (
            report.critical_keywords
            + report.important_keywords
            + report.optional_keywords
        ):

            gain = 0.0

            if item.priority == "CRITICAL":
                gain = 3.5

            elif item.priority == "HIGH":
                gain = 2.0

            elif item.priority == "MEDIUM":
                gain = 1.0

            else:
                gain = 0.5

            prediction[item.keyword] = gain

        return prediction

    # --------------------------------------------------

    def export_json(
        self,
        report: KeywordReport,
    ) -> Dict:

        return {

            "overall_keyword_score": report.overall_keyword_score,

            "coverage_score": report.coverage_score,

            "density_score": report.density_score,

            "placement_score": report.placement_score,

            "critical_keywords": [

                vars(k)

                for k in report.critical_keywords

            ],

            "important_keywords": [

                vars(k)

                for k in report.important_keywords

            ],

            "optional_keywords": [

                vars(k)

                for k in report.optional_keywords

            ],

            "predicted_keyword_gain":

                self.keyword_gain_prediction(report)

        }