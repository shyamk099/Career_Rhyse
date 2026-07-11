"""
semantic_matcher.py

Enterprise Semantic Intelligence Engine

Purpose
-------
Move beyond exact keyword matching.

Instead of matching words,
match concepts.

Example

AWS Glue

↓

ETL

↓

Spark

↓

PySpark

↓

Databricks

↓

Data Engineering

All become related.

This engine powers

• Evidence Engine
• Optimization Planner
• ATS Emulator
"""

from __future__ import annotations

from dataclasses import dataclass, field

from typing import Dict
from typing import List
from typing import Optional

import logging

logger = logging.getLogger(__name__)


# ==========================================================
# MODELS
# ==========================================================

@dataclass
class SemanticMatch:

    query: str

    matched_skill: str

    similarity: float

    relationship: str

    confidence: float

    source: str


@dataclass
class SemanticResult:

    query: str

    matches: List[SemanticMatch] = field(default_factory=list)

    best_match: Optional[SemanticMatch] = None

    supported: bool = False


# ==========================================================
# KNOWLEDGE GRAPH
# ==========================================================

TECH_GRAPH = {

    "python":[

        "pandas",

        "numpy",

        "pyspark",

        "flask",

        "fastapi",

        "django",

    ],

    "spark":[

        "pyspark",

        "databricks",

        "delta lake",

        "etl",

        "data engineering",

    ],

    "aws":[

        "lambda",

        "glue",

        "s3",

        "emr",

        "athena",

        "redshift",

    ],

    "azure":[

        "data factory",

        "synapse",

        "databricks",

        "blob storage",

    ],

    "gcp":[

        "bigquery",

        "dataflow",

        "pubsub",

    ],

    "sql":[

        "postgresql",

        "mysql",

        "oracle",

        "sql server",

        "redshift",

    ],

    "docker":[

        "kubernetes",

        "container",

        "helm",

    ],

    "kubernetes":[

        "helm",

        "container",

        "docker",

    ],

    "llm":[

        "rag",

        "langchain",

        "bedrock",

        "openai",

        "claude",

    ],

}


# ==========================================================
# ENGINE
# ==========================================================

class SemanticMatcher:

    def __init__(

        self,

        ontology=None,

    ):

        self.ontology = ontology

    # ------------------------------------------------------

    def match(

        self,

        query:str,

        resume_skills:List[str],

    )->SemanticResult:

        logger.info(

            "Semantic matching %s",

            query,

        )

        query_lower=query.lower()

        matches=[]

        for skill in resume_skills:

            score=self._score(

                query_lower,

                skill.lower(),

            )

            if score<=0:

                continue

            matches.append(

                SemanticMatch(

                    query=query,

                    matched_skill=skill,

                    similarity=score,

                    relationship=self._relationship(

                        query_lower,

                        skill.lower(),

                    ),

                    confidence=self._confidence(

                        score,

                    ),

                    source="knowledge_graph",

                )

            )

        matches.sort(

            key=lambda x:x.similarity,

            reverse=True,

        )

        best=matches[0] if matches else None

        return SemanticResult(

            query=query,

            matches=matches,

            best_match=best,

            supported=best is not None,

        )

    # ------------------------------------------------------

    def _score(

        self,

        query:str,

        skill:str,

    )->float:

        if query==skill:

            return 100

        if self.ontology:

            aliases=self.ontology.get(

                query,

                [],

            )

            if skill in aliases:

                return 95

        family=TECH_GRAPH.get(

            query,

            [],

        )

        if skill in family:

            return 85

        reverse=TECH_GRAPH.get(

            skill,

            [],

        )

        if query in reverse:

            return 85

        if query in skill:

            return 70

        if skill in query:

            return 70

        return 0


            # ------------------------------------------------------

    def _relationship(
        self,
        query: str,
        skill: str,
    ) -> str:

        """
        Explain WHY two skills matched.
        """

        if query == skill:
            return "exact_match"

        if self.ontology:

            aliases = self.ontology.get(query, [])

            if skill in aliases:
                return "ontology_match"

        family = TECH_GRAPH.get(query, [])

        if skill in family:
            return "technology_family"

        reverse = TECH_GRAPH.get(skill, [])

        if query in reverse:
            return "reverse_family"

        if query in skill or skill in query:
            return "partial_match"

        return "related"

    # ------------------------------------------------------

    def _confidence(
        self,
        score: float,
    ) -> float:

        """
        Convert semantic score to confidence.
        """

        if score >= 95:
            return 0.99

        if score >= 90:
            return 0.95

        if score >= 80:
            return 0.90

        if score >= 70:
            return 0.80

        if score >= 60:
            return 0.70

        return 0.50

    # ------------------------------------------------------

    def rank_matches(
        self,
        query: str,
        resume_skills: List[str],
    ) -> List[SemanticMatch]:

        result = self.match(
            query,
            resume_skills,
        )

        return sorted(
            result.matches,
            key=lambda x: (
                x.similarity,
                x.confidence,
            ),
            reverse=True,
        )

    # ------------------------------------------------------

    def transferable_skills(
        self,
        query: str,
        resume_skills: List[str],
    ) -> List[SemanticMatch]:

        """
        Return only technology-family matches.

        Example

        AWS Glue

        ↓

        ETL

        ↓

        Spark

        ↓

        Data Engineering
        """

        ranked = self.rank_matches(
            query,
            resume_skills,
        )

        transferable = []

        for item in ranked:

            if item.relationship in [

                "technology_family",

                "reverse_family",

                "ontology_match",

            ]:

                transferable.append(item)

        return transferable

    # ------------------------------------------------------

    def recommend_keyword_usage(
        self,
        query: str,
        resume_skills: List[str],
    ) -> Dict:

        """
        Recommendation for ATS Optimizer.
        """

        result = self.match(
            query,
            resume_skills,
        )

        if result.supported:

            return {

                "keyword": query,

                "status": "SUPPORTED",

                "best_match": result.best_match.matched_skill,

                "confidence": result.best_match.confidence,

                "relationship": result.best_match.relationship,

                "recommendation":

                    "Safe to introduce this keyword if evidence exists."

            }

        return {

            "keyword": query,

            "status": "NOT_SUPPORTED",

            "recommendation":

                "Do not introduce this keyword."

        }

    # ------------------------------------------------------

    def export_json(
        self,
        result: SemanticResult,
    ) -> Dict:

        return {

            "query": result.query,

            "supported": result.supported,

            "best_match":

                {

                    "matched_skill":

                        result.best_match.matched_skill,

                    "similarity":

                        result.best_match.similarity,

                    "confidence":

                        result.best_match.confidence,

                    "relationship":

                        result.best_match.relationship,

                }

                if result.best_match

                else None,

            "matches":[

                {

                    "matched_skill":m.matched_skill,

                    "similarity":m.similarity,

                    "relationship":m.relationship,

                    "confidence":m.confidence,

                }

                for m in result.matches

            ]

        }

    # ------------------------------------------------------

    def planner_payload(
        self,
        jd_keywords: List[str],
        resume_skills: List[str],
    ) -> List[Dict]:

        """
        Payload consumed by Optimization Planner.
        """

        payload = []

        for keyword in jd_keywords:

            payload.append(

                self.recommend_keyword_usage(

                    keyword,

                    resume_skills,

                )

            )

        return payload

    # ------------------------------------------------------

    def evidence_payload(
        self,
        jd_keywords: List[str],
        resume_skills: List[str],
    ) -> Dict[str, List[SemanticMatch]]:

        """
        Payload consumed by Evidence Engine.
        """

        payload = {}

        for keyword in jd_keywords:

            payload[keyword] = self.transferable_skills(

                keyword,

                resume_skills,

            )

        return payload