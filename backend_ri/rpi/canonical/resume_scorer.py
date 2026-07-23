"""
ResumeScorer – Phase 6 Canonical Resume Engine.

Generates multi-dimensional resume quality, completeness,
and ATS fitness scores (0-100) with actionable recommendations.
"""

from typing import Dict, Any, List, Tuple
from ..models.resume_document import ResumeDocument
from ..models.canonical import ResumeScore
from ..utils.logger import setup_logger

logger = setup_logger("RPI.ResumeScorer")

# Scoring weights (must sum to 1.0)
WEIGHTS = {
    "contact_completeness": 0.20,
    "experience_quality":   0.30,
    "education_quality":    0.15,
    "skills_density":       0.20,
    "ats_fitness":          0.10,
    "readability":          0.05,
}

# Grade boundaries
GRADE_BANDS = [
    (90, "A+"),
    (80, "A"),
    (70, "B+"),
    (60, "B"),
    (50, "C+"),
    (40, "C"),
    (30, "D"),
    (0,  "F"),
]


def _grade(score: int) -> str:
    for threshold, grade in GRADE_BANDS:
        if score >= threshold:
            return grade
    return "F"


class ResumeScorer:
    """
    Computes 6-dimensional resume quality score and generates recommendations.

    Dimensions:
    - contact_completeness  (20%): From ContactIntelligence completeness score
    - experience_quality    (30%): Entry count × confidence × achievements bonus
    - education_quality     (15%): Degree level × grade presence bonus
    - skills_density        (20%): Total skills count mapped 0→100 (cap at 30 skills)
    - ats_fitness           (10%): Presence of key ATS fields
    - readability            (5%): Section count × heading presence bonus
    """

    def score(self, resume_doc: ResumeDocument) -> ResumeScore:
        """
        Computes full ResumeScore from populated ResumeDocument.

        Returns:
            ResumeScore with all dimensions scored and recommendations generated.
        """
        logger.debug("ResumeScorer computing resume score")

        contact_score, contact_breakdown = self._score_contact(resume_doc)
        experience_score, experience_breakdown = self._score_experience(resume_doc)
        education_score, education_breakdown = self._score_education(resume_doc)
        skills_score, skills_breakdown = self._score_skills(resume_doc)
        ats_score, ats_breakdown = self._score_ats(resume_doc)
        readability_score, readability_breakdown = self._score_readability(resume_doc)

        overall = int(
            contact_score    * WEIGHTS["contact_completeness"] +
            experience_score * WEIGHTS["experience_quality"] +
            education_score  * WEIGHTS["education_quality"] +
            skills_score     * WEIGHTS["skills_density"] +
            ats_score        * WEIGHTS["ats_fitness"] +
            readability_score * WEIGHTS["readability"]
        )
        overall = min(100, max(0, overall))

        recommendations = self._generate_recommendations(
            resume_doc,
            contact_score, experience_score, education_score,
            skills_score, ats_score, readability_score
        )

        scoring_breakdown = {
            "weights": WEIGHTS,
            "contact_completeness": contact_breakdown,
            "experience_quality": experience_breakdown,
            "education_quality": education_breakdown,
            "skills_density": skills_breakdown,
            "ats_fitness": ats_breakdown,
            "readability": readability_breakdown,
        }

        result = ResumeScore(
            overall_score=overall,
            contact_completeness=contact_score,
            experience_quality=experience_score,
            education_quality=education_score,
            skills_density=skills_score,
            ats_fitness=ats_score,
            readability=readability_score,
            scoring_breakdown=scoring_breakdown,
            grade=_grade(overall),
            recommendations=recommendations,
        )

        logger.debug(f"ResumeScorer computed | Overall: {overall} | Grade: {result.grade}")
        return result

    # ------------------------------------------------------------------
    # Dimension scorers
    # ------------------------------------------------------------------

    def _score_contact(self, resume_doc: ResumeDocument) -> Tuple[int, Dict]:
        """Score from ContactIntelligence.completeness.score (already 0-100)."""
        base = 0
        detail = {"source": "contact_intelligence.completeness.score"}
        if resume_doc.contact_intelligence and resume_doc.contact_intelligence.completeness:
            base = resume_doc.contact_intelligence.completeness.score
            detail["raw_completeness_score"] = base
        return min(100, max(0, base)), detail

    def _score_experience(self, resume_doc: ResumeDocument) -> Tuple[int, Dict]:
        """
        Experience quality: number of entries × avg confidence × bonuses.
        Max score: 100
        """
        if not resume_doc.experience_intelligence:
            return 0, {"source": "experience_intelligence", "entries": 0}

        entries = resume_doc.experience_intelligence.experiences
        if not entries:
            return 0, {"source": "experience_intelligence", "entries": 0}

        # Base: 40 points for having at least one entry
        score = 40
        entry_count = len(entries)

        # +20 for each additional entry (max +40 for 3+)
        score += min(40, (entry_count - 1) * 20)

        # Avg confidence bonus (0-10)
        avg_conf = sum(e.confidence for e in entries) / len(entries)
        score += int(avg_conf * 10)

        # Achievements bonus: +10 if any entry has achievements
        has_achievements = any(e.achievements for e in entries)
        score += 10 if has_achievements else 0

        detail = {
            "source": "experience_intelligence",
            "entries": entry_count,
            "avg_confidence": round(avg_conf, 2),
            "has_achievements": has_achievements,
        }
        return min(100, max(0, score)), detail

    def _score_education(self, resume_doc: ResumeDocument) -> Tuple[int, Dict]:
        """
        Education quality based on degree level.

        Degree level map:
          PhD / Doctorate     → 100
          Master's / MS / MBA → 85
          B.Tech / B.E / BA   → 70
          Diploma             → 50
          High School / SSC   → 30
          Unknown             → 20
        """
        DEGREE_SCORES = {
            "phd": 100, "doctorate": 100, "doctor": 100,
            "m.tech": 85, "m.sc": 85, "ms": 85, "mba": 85, "master": 85, "m.e": 85,
            "b.tech": 70, "b.e": 70, "b.sc": 70, "bachelor": 70, "be": 70, "btech": 70,
            "diploma": 50,
            "ssc": 30, "high school": 30, "hsc": 35, "12th": 35, "10th": 30,
        }

        if not resume_doc.education_intelligence or not resume_doc.education_intelligence.education_entries:
            return 0, {"source": "education_intelligence", "entries": 0}

        # Highest scoring degree
        best_score = 20
        best_degree = None
        for edu in resume_doc.education_intelligence.education_entries:
            deg = edu.degree.value if edu.degree else ""
            deg_lower = deg.lower()
            for key, val in DEGREE_SCORES.items():
                if key in deg_lower:
                    if val > best_score:
                        best_score = val
                        best_degree = deg

        # +5 if grade present
        has_grade = any(e.grade for e in resume_doc.education_intelligence.education_entries)
        if has_grade:
            best_score = min(100, best_score + 5)

        detail = {
            "source": "education_intelligence",
            "entries": len(resume_doc.education_intelligence.education_entries),
            "best_degree": best_degree,
            "has_grade": has_grade,
        }
        return min(100, max(0, best_score)), detail

    def _score_skills(self, resume_doc: ResumeDocument) -> Tuple[int, Dict]:
        """Skills density: total skills count mapped to 0-100 (30 skills = 100)."""
        if not resume_doc.skills_intelligence:
            return 0, {"source": "skills_intelligence", "total_skills": 0}

        total = len(resume_doc.skills_intelligence.skills)
        score = min(100, int((total / 30.0) * 100))
        detail = {
            "source": "skills_intelligence",
            "total_skills": total,
            "target": 30,
        }
        return score, detail

    def _score_ats(self, resume_doc: ResumeDocument) -> Tuple[int, Dict]:
        """
        ATS fitness: presence of 10 key fields (10 points each).

        Fields: name, email, phone, location, experience, education,
                skills, linkedin, summary_section, certifications
        """
        checks = {}

        contact = resume_doc.contact_intelligence
        checks["has_name"]        = bool(contact and contact.full_name and contact.full_name.value)
        checks["has_email"]       = bool(contact and contact.emails)
        checks["has_phone"]       = bool(contact and contact.phones)
        checks["has_location"]    = bool(contact and contact.location)
        checks["has_linkedin"]    = bool(contact and contact.linkedin)
        checks["has_experience"]  = bool(resume_doc.experience_intelligence and resume_doc.experience_intelligence.experiences)
        checks["has_education"]   = bool(resume_doc.education_intelligence and resume_doc.education_intelligence.education_entries)
        checks["has_skills"]      = bool(resume_doc.skills_intelligence and resume_doc.skills_intelligence.skills)
        checks["has_certifications"] = bool(resume_doc.certification_intelligence and resume_doc.certification_intelligence.certifications)
        checks["has_summary"]     = any(
            any(kw in (getattr(s, "label", "") or "").upper() for kw in ["SUMMARY", "OBJECTIVE", "PROFILE"])
            for s in (resume_doc.sections or [])
        )

        passed = sum(1 for v in checks.values() if v)
        score = passed * 10

        detail = {"source": "ats_fitness", "checks": checks, "passed": passed, "total": 10}
        return min(100, score), detail

    def _score_readability(self, resume_doc: ResumeDocument) -> Tuple[int, Dict]:
        """
        Readability: based on section count and heading presence.
        3+ sections → 60 base; 5+ → 80 base; 7+ → 100
        """
        section_count = len(resume_doc.sections or [])
        if section_count >= 7:
            score = 100
        elif section_count >= 5:
            score = 80
        elif section_count >= 3:
            score = 60
        elif section_count >= 1:
            score = 40
        else:
            score = 0

        detail = {"source": "readability", "section_count": section_count}
        return score, detail

    # ------------------------------------------------------------------
    # Recommendations
    # ------------------------------------------------------------------

    def _generate_recommendations(
        self,
        resume_doc: ResumeDocument,
        contact_score: int,
        experience_score: int,
        education_score: int,
        skills_score: int,
        ats_score: int,
        readability_score: int,
    ) -> List[str]:
        """Generates actionable improvement recommendations."""
        recs: List[str] = []
        contact = resume_doc.contact_intelligence

        # Contact recommendations
        if contact:
            if not contact.linkedin:
                recs.append("Add a LinkedIn profile URL to improve professional discoverability and ATS ranking.")
            if not contact.github:
                recs.append("Add a GitHub profile URL to showcase technical contributions.")
            if not contact.full_name or not contact.full_name.value:
                recs.append("Ensure your full name is clearly placed at the top of the resume.")

        # Experience recommendations
        if resume_doc.experience_intelligence:
            entries = resume_doc.experience_intelligence.experiences
            if entries:
                no_achievements = [e for e in entries if not e.achievements]
                if no_achievements:
                    recs.append("Add quantified achievements (e.g., 'Reduced processing time by 30%') to experience entries.")
                no_tech = [e for e in entries if not e.technologies]
                if no_tech:
                    recs.append("List specific technologies used in each experience entry to improve skill keyword matching.")
            else:
                recs.append("Add at least one work experience entry to significantly improve your resume score.")

        # Skills recommendations
        if skills_score < 60:
            recs.append("Expand your skills section. Aim for 15–30 relevant technical skills for better ATS coverage.")
        elif skills_score < 80:
            recs.append("Add more skills relevant to your target role to improve ATS keyword matching.")

        # Education recommendations
        if education_score < 50:
            recs.append("Ensure your highest educational qualification is clearly listed with institution, degree, and graduation year.")

        # ATS recommendations
        if ats_score < 70:
            missing_ats = []
            if contact and not contact.emails:
                missing_ats.append("email")
            if contact and not contact.phones:
                missing_ats.append("phone number")
            if contact and not contact.location:
                missing_ats.append("location")
            if missing_ats:
                recs.append(f"Add missing contact fields ({', '.join(missing_ats)}) to improve ATS parsing.")

        # Readability recommendations
        if readability_score < 60:
            recs.append("Organize your resume into clearly labeled sections (Summary, Experience, Education, Skills, Certifications).")

        # Certifications
        if not (resume_doc.certification_intelligence and resume_doc.certification_intelligence.certifications):
            recs.append("Add industry-recognized certifications to strengthen your professional credibility.")

        return recs
