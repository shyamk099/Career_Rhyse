"""
CareerProfileBuilder – Phase 6 Canonical Resume Engine.

Builds the authoritative CareerProfile including seniority detection,
domain classification, and canonical timelines.
"""

import json
import os
from typing import List, Dict, Any, Optional, Tuple
from ..models.resume_document import ResumeDocument
from ..models.canonical import CareerProfile
from ..utils.logger import setup_logger

logger = setup_logger("RPI.CareerProfileBuilder")

_CONFIG_PATH = os.path.join(os.path.dirname(__file__), "..", "resources", "seniority_config.json")


def _load_config() -> Dict[str, Any]:
    try:
        with open(_CONFIG_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {
            "thresholds": {
                "fresher":   {"min_months": 0,   "max_months": 11 },
                "junior":    {"min_months": 12,  "max_months": 35 },
                "mid":       {"min_months": 36,  "max_months": 71 },
                "senior":    {"min_months": 72,  "max_months": 119},
                "lead":      {"min_months": 120, "max_months": 179},
                "principal": {"min_months": 180, "max_months": 239},
            },
            "title_overrides": {
                "c_level":   ["ceo","cto","coo","ciso","cfo","chief","president","founder"],
                "principal": ["principal","distinguished","staff engineer","fellow"],
                "lead":      ["lead","tech lead","team lead","engineering manager","head of","director"],
                "senior":    ["senior","sr.","sr "],
                "junior":    ["junior","jr.","jr ","associate","trainee","intern"],
            },
            "domain_keywords": {
                "General Software Engineering": []
            }
        }


_CONFIG = _load_config()


class CareerProfileBuilder:
    """
    Builds CareerProfile from Phase 5 experience, education, and skills intelligence.

    Responsibilities:
    - Sort experience + education timelines chronologically
    - Detect seniority level using months + title heuristics
    - Detect primary domain from skills + job titles
    - Select top skills ranked by confidence × mentioned_count
    """

    def build(self, resume_doc: ResumeDocument, entity_index: Dict[str, Any]) -> CareerProfile:
        """
        Constructs authoritative CareerProfile.

        Args:
            resume_doc: Populated ResumeDocument from Phase 5.
            entity_index: Deduplicated entity index from Deduplicator.

        Returns:
            CareerProfile with seniority, domain, timelines, and top skills.
        """
        logger.debug("CareerProfileBuilder building career profile")

        # Current company and designation
        current_company, current_designation = self._get_current_role(resume_doc)

        # Total experience
        total_months = 0
        total_text = "No Experience"
        career_gaps: List[Dict[str, Any]] = []
        if resume_doc.experience_intelligence:
            total_months = resume_doc.experience_intelligence.total_experience_months
            total_text = resume_doc.experience_intelligence.total_experience_text
            career_gaps = resume_doc.experience_intelligence.timeline.career_gaps if resume_doc.experience_intelligence.timeline else []

        # Seniority
        seniority = self._detect_seniority(total_months, current_designation)

        # Domain
        primary_domain, secondary_domains = self._detect_domain(resume_doc)

        # Top skills (ranked by confidence * mentioned_count, top 10)
        top_skills = self._rank_top_skills(entity_index.get("skills", []))

        # Top technologies (deduplicated list of technical skill names)
        top_technologies = [
            s["skill_name"] for s in top_skills
            if s.get("category", "") not in ("Soft Skills",)
        ][:10]

        # Career timeline (sorted by start_date desc)
        career_timeline = self._build_career_timeline(entity_index.get("experiences", []))

        # Education timeline (sorted by end_date desc)
        education_timeline = self._build_education_timeline(entity_index.get("education", []))

        # Highest degree
        highest_degree = self._detect_highest_degree(resume_doc)

        profile = CareerProfile(
            current_company=current_company,
            current_designation=current_designation,
            total_experience_months=total_months,
            total_experience_text=total_text,
            seniority_level=seniority,
            primary_domain=primary_domain,
            secondary_domains=secondary_domains,
            top_skills=top_skills[:10],
            top_technologies=top_technologies,
            career_timeline=career_timeline,
            education_timeline=education_timeline,
            highest_degree=highest_degree,
            career_gaps=career_gaps if isinstance(career_gaps, list) else [],
        )

        logger.debug(f"CareerProfileBuilder built profile | Seniority: {seniority} | Domain: {primary_domain}")
        return profile

    def _get_current_role(self, resume_doc: ResumeDocument) -> Tuple[Optional[str], Optional[str]]:
        """Returns (current_company, current_designation) from most recent experience."""
        if not resume_doc.experience_intelligence or not resume_doc.experience_intelligence.experiences:
            return None, None
        current = next((e for e in resume_doc.experience_intelligence.experiences if e.is_current), None)
        if not current:
            current = resume_doc.experience_intelligence.experiences[0]
        company = current.company.value if current.company else None
        designation = current.designation.value if current.designation else None
        return company, designation

    def _detect_seniority(self, total_months: int, designation: Optional[str]) -> str:
        """
        Detects seniority level using months of experience + title heuristics.

        Title overrides take precedence over month thresholds.
        """
        overrides = _CONFIG.get("title_overrides", {})
        title_lower = (designation or "").lower()

        # Title overrides (highest specificity first)
        for level in ("c_level", "principal", "lead", "senior", "junior"):
            keywords = overrides.get(level, [])
            if any(kw in title_lower for kw in keywords):
                return {
                    "c_level":   "C-Level",
                    "principal": "Principal",
                    "lead":      "Lead",
                    "senior":    "Senior",
                    "junior":    "Junior",
                }[level]

        # Month-based thresholds
        thresholds = _CONFIG.get("thresholds", {})
        for level, bounds in thresholds.items():
            if bounds["min_months"] <= total_months <= bounds["max_months"]:
                return level.capitalize()

        # Above all thresholds → Principal
        return "Principal"

    def _detect_domain(self, resume_doc: ResumeDocument) -> Tuple[str, List[str]]:
        """
        Detects primary and secondary domains from skills and job titles.

        Uses domain_keywords from seniority_config.json.
        """
        domain_keywords: Dict[str, List[str]] = _CONFIG.get("domain_keywords", {})
        domain_scores: Dict[str, int] = {d: 0 for d in domain_keywords}

        # Score from skills
        if resume_doc.skills_intelligence:
            for skill in resume_doc.skills_intelligence.skills:
                skill_lower = skill.normalized_skill.lower()
                for domain, keywords in domain_keywords.items():
                    if any(kw in skill_lower for kw in keywords):
                        domain_scores[domain] = domain_scores.get(domain, 0) + 1

        # Score from experience responsibilities + company
        if resume_doc.experience_intelligence:
            for exp in resume_doc.experience_intelligence.experiences:
                resp_text = " ".join(exp.responsibilities).lower()
                for domain, keywords in domain_keywords.items():
                    for kw in keywords:
                        if kw in resp_text:
                            domain_scores[domain] = domain_scores.get(domain, 0) + 1

        # Sort by score
        ranked = sorted(domain_scores.items(), key=lambda x: x[1], reverse=True)
        ranked = [(d, s) for d, s in ranked if s > 0]

        if not ranked:
            return "General Software Engineering", []

        primary = ranked[0][0]
        secondary = [d for d, _ in ranked[1:3]]
        return primary, secondary

    def _rank_top_skills(self, skills: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Ranks skills by confidence × mentioned_count, returns top 10."""
        def score(s: Dict) -> float:
            return s.get("confidence", 0.0) * max(s.get("mentioned_count", 1), 1)

        ranked = sorted(skills, key=score, reverse=True)
        return [
            {
                "skill_id": s["skill_id"],
                "skill_name": s["skill_name"],
                "category": s.get("category"),
                "proficiency": s.get("proficiency"),
                "confidence": s.get("confidence"),
                "mentioned_count": s.get("mentioned_count", 1),
                "source_locations": s.get("source_locations", []),
            }
            for s in ranked[:10]
        ]

    def _build_career_timeline(self, experiences: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Returns experiences sorted by start_date descending (most recent first)."""
        def sort_key(e: Dict) -> str:
            sd = e.get("start_date") or ""
            return sd if sd else "0000-00"

        return sorted(experiences, key=sort_key, reverse=True)

    def _build_education_timeline(self, education: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Returns education entries sorted by end_date descending."""
        def sort_key(e: Dict) -> str:
            ed = e.get("end_date") or ""
            return ed if ed else "0000-00"

        return sorted(education, key=sort_key, reverse=True)

    def _detect_highest_degree(self, resume_doc: ResumeDocument) -> Optional[str]:
        """Identifies highest academic degree from education intelligence."""
        if not resume_doc.education_intelligence:
            return None
        if resume_doc.education_intelligence.timeline:
            return resume_doc.education_intelligence.timeline.highest_degree
        entries = resume_doc.education_intelligence.education_entries
        if entries and entries[0].degree:
            return entries[0].degree.value
        return None
