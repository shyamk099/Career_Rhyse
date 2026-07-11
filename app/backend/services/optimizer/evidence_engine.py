"""
evidence_engine.py

Enterprise Evidence Intelligence Engine

This module decides whether a keyword, technology,
or responsibility is actually supported by the resume.

Nothing can be rewritten unless evidence exists.
"""

from __future__ import annotations

import re
import logging

from dataclasses import dataclass, field
from typing import List, Dict, Optional

logger = logging.getLogger(__name__)


# ==========================================================
# MODELS
# ==========================================================

@dataclass
class Evidence:

    section: str

    bullet_id: Optional[int]

    text: str

    score: float

    confidence: float

    matched_terms: List[str] = field(default_factory=list)


@dataclass
class EvidenceResult:

    keyword: str

    supported: bool

    confidence: float

    best_evidence: Optional[Evidence]

    all_evidence: List[Evidence] = field(default_factory=list)


# ==========================================================
# ENGINE
# ==========================================================

class EvidenceEngine:

    def __init__(

        self,

        resume_sections: Dict[str, List[str]],

        ontology=None,

    ):

        self.sections = resume_sections

        self.ontology = ontology

    # ------------------------------------------------------

    def evaluate(

        self,

        keyword: str,

    ) -> EvidenceResult:

        logger.info(

            "Evaluating evidence for %s",

            keyword,

        )

        evidence = []

        for section_name, bullets in self.sections.items():

            for idx, bullet in enumerate(bullets):

                score = self._score_bullet(

                    keyword,

                    bullet,

                )

                if score > 0:

                    evidence.append(

                        Evidence(

                            section=section_name,

                            bullet_id=idx,

                            text=bullet,

                            score=score,

                            confidence=self._confidence(score),

                            matched_terms=self._matched_terms(

                                keyword,

                                bullet,

                            ),

                        )

                    )

        evidence.sort(

            key=lambda x: x.score,

            reverse=True,

        )

        best = evidence[0] if evidence else None

        return EvidenceResult(

            keyword=keyword,

            supported=best is not None,

            confidence=best.confidence if best else 0,

            best_evidence=best,

            all_evidence=evidence,

        )

    # ------------------------------------------------------

    def evaluate_many(

        self,

        keywords: List[str],

    ) -> Dict[str, EvidenceResult]:

        results = {}

        for keyword in keywords:

            results[keyword] = self.evaluate(

                keyword

            )

        return results

    # ------------------------------------------------------

    def _score_bullet(

        self,

        keyword: str,

        bullet: str,

    ) -> float:

        bullet_lower = bullet.lower()

        keyword_lower = keyword.lower()

        score = 0

        # exact match

        if keyword_lower in bullet_lower:

            score += 100

        # ontology match

        if self.ontology:

            synonyms = self.ontology.get(

                keyword_lower,

                []

            )

            for synonym in synonyms:

                if synonym.lower() in bullet_lower:

                    score += 80

        # partial words

        words = keyword_lower.split()

        for word in words:

            if len(word) < 3:

                continue

            if word in bullet_lower:

                score += 20

        # quantified achievement bonus

        if re.search(

            r"\d+%|\d+\+|\$|₹",

            bullet,

        ):

            score += 15

        # action verb bonus

        if re.match(

            r"^(led|built|developed|implemented|designed|created|optimized)",

            bullet.strip(),

            re.I,

        ):

            score += 10

        return score

            # ------------------------------------------------------

    def _confidence(
        self,
        score: float,
    ) -> float:

        """
        Convert raw evidence score into confidence.
        """

        if score >= 140:
            return 0.99

        if score >= 110:
            return 0.95

        if score >= 90:
            return 0.90

        if score >= 70:
            return 0.80

        if score >= 50:
            return 0.70

        return 0.50

    # ------------------------------------------------------

    def _matched_terms(
        self,
        keyword: str,
        bullet: str,
    ) -> List[str]:

        matches = []

        bullet_lower = bullet.lower()

        keyword_lower = keyword.lower()

        if keyword_lower in bullet_lower:
            matches.append(keyword)

        if self.ontology:

            synonyms = self.ontology.get(
                keyword_lower,
                [],
            )

            for synonym in synonyms:

                if synonym.lower() in bullet_lower:

                    matches.append(synonym)

        return sorted(set(matches))

    # ------------------------------------------------------

    def rank_keywords(
        self,
        keywords: List[str],
    ) -> List[EvidenceResult]:

        """
        Rank keywords by evidence strength.
        """

        ranked = []

        for keyword in keywords:

            result = self.evaluate(keyword)

            ranked.append(result)

        ranked.sort(

            key=lambda x: (

                x.confidence,

                x.best_evidence.score
                if x.best_evidence
                else 0,

            ),

            reverse=True,

        )

        return ranked

    # ------------------------------------------------------

    def transferable_match(
        self,
        keyword: str,
    ) -> Optional[Evidence]:

        """
        Find transferable technology evidence.

        Example

        AWS Glue

        ↓

        Spark

        ↓

        ETL

        ↓

        Data Pipeline
        """

        if not self.ontology:

            return None

        keyword_lower = keyword.lower()

        family = self.ontology.get(

            keyword_lower,

            [],

        )

        best = None

        best_score = 0

        for section, bullets in self.sections.items():

            for idx, bullet in enumerate(bullets):

                bullet_lower = bullet.lower()

                score = 0

                matched = []

                for item in family:

                    if item.lower() in bullet_lower:

                        score += 30

                        matched.append(item)

                if score > best_score:

                    best_score = score

                    best = Evidence(

                        section=section,

                        bullet_id=idx,

                        text=bullet,

                        score=score,

                        confidence=self._confidence(score),

                        matched_terms=matched,

                    )

        return best

    # ------------------------------------------------------

    def recommendation(
        self,
        keyword: str,
    ) -> Dict:

        """
        Final recommendation for Optimization Planner.
        """

        result = self.evaluate(keyword)

        if result.supported:

            return {

                "keyword": keyword,

                "action": "REPHRASE",

                "confidence": result.confidence,

                "evidence": result.best_evidence.text,

                "section": result.best_evidence.section,

                "bullet_id": result.best_evidence.bullet_id,

            }

        transfer = self.transferable_match(keyword)

        if transfer:

            return {

                "keyword": keyword,

                "action": "TRANSFERABLE",

                "confidence": transfer.confidence,

                "evidence": transfer.text,

                "section": transfer.section,

                "bullet_id": transfer.bullet_id,

            }

        return {

            "keyword": keyword,

            "action": "GAP_FLAG",

            "confidence": 1.0,

            "reason": "No supporting evidence found.",

        }

    # ------------------------------------------------------

    def export_json(
        self,
        result: EvidenceResult,
    ) -> Dict:

        return {

            "keyword": result.keyword,

            "supported": result.supported,

            "confidence": result.confidence,

            "best_evidence":

                {

                    "section": result.best_evidence.section,

                    "bullet_id": result.best_evidence.bullet_id,

                    "score": result.best_evidence.score,

                    "matched_terms": result.best_evidence.matched_terms,

                    "text": result.best_evidence.text,

                }

                if result.best_evidence

                else None,

            "all_evidence":[

                {

                    "section": e.section,

                    "bullet_id": e.bullet_id,

                    "score": e.score,

                    "confidence": e.confidence,

                    "matched_terms": e.matched_terms,

                    "text": e.text,

                }

                for e in result.all_evidence

            ]

        }

    # ------------------------------------------------------

    def planner_payload(
        self,
        keywords: List[str],
    ) -> List[Dict]:

        """
        Converts evidence into payload
        for Optimization Planner.
        """

        payload = []

        for keyword in keywords:

            payload.append(

                self.recommendation(keyword)

            )

        return payload