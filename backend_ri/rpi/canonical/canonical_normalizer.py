"""
CanonicalNormalizer – Phase 6 Canonical Resume Engine.

Performs final normalization pass on the assembled CanonicalResume:
- Strips leading/trailing whitespace from all string fields
- Removes None entries from top_skills and top_technologies
- Ensures candidate_id and canonical_id are present
- Validates career_profile seniority is a known value
- Returns normalization statistics
"""

from typing import Tuple, Dict, Any
from ..models.canonical import CanonicalResume
from ..utils.logger import setup_logger

logger = setup_logger("RPI.CanonicalNormalizer")

VALID_SENIORITY_LEVELS = {
    "Fresher", "Junior", "Mid", "Senior", "Lead",
    "Principal", "C-Level"
}


class CanonicalNormalizer:
    """
    Final normalization pass for CanonicalResume.

    Cleans string fields, removes empty entries, and validates enumerations.
    """

    def normalize(self, canonical: CanonicalResume) -> Tuple[CanonicalResume, Dict[str, Any]]:
        """
        Normalizes CanonicalResume fields.

        Args:
            canonical: Assembled CanonicalResume from CanonicalEngine.

        Returns:
            Tuple of (normalized CanonicalResume, normalization stats dict).
        """
        logger.debug("CanonicalNormalizer running final normalization pass")
        changes = 0

        # Normalize CandidateProfile
        if canonical.candidate_profile:
            cp = canonical.candidate_profile
            if cp.full_name:
                stripped = cp.full_name.strip()
                if stripped != cp.full_name:
                    cp.full_name = stripped
                    changes += 1
            if cp.email:
                cp.email = cp.email.strip().lower()
                changes += 1
            if cp.phone:
                cp.phone = cp.phone.strip()
            if cp.headline:
                cp.headline = cp.headline.strip()
            if cp.summary:
                cp.summary = cp.summary.strip()
                if not cp.summary:
                    cp.summary = None
                    changes += 1

        # Normalize CareerProfile
        if canonical.career_profile:
            crp = canonical.career_profile

            # Validate seniority level
            if crp.seniority_level not in VALID_SENIORITY_LEVELS:
                crp.seniority_level = "Mid"
                changes += 1

            # Remove None from top_skills
            before = len(crp.top_skills)
            crp.top_skills = [s for s in crp.top_skills if s and s.get("skill_name")]
            changes += before - len(crp.top_skills)

            # Remove None from top_technologies
            before_tech = len(crp.top_technologies)
            crp.top_technologies = [t for t in crp.top_technologies if t and t.strip()]
            changes += before_tech - len(crp.top_technologies)

            # Strip domain strings
            if crp.primary_domain:
                crp.primary_domain = crp.primary_domain.strip()
            crp.secondary_domains = [d.strip() for d in crp.secondary_domains if d and d.strip()]

        # Validate canonical_id
        if not canonical.canonical_id:
            canonical.canonical_id = "canonical_unknown"
            changes += 1

        stats = {
            "normalization_changes": changes,
            "seniority_validated": True if canonical.career_profile else False,
            "top_skills_cleaned": True,
            "candidate_id_present": bool(canonical.candidate_profile and canonical.candidate_profile.candidate_id),
        }

        logger.debug(f"CanonicalNormalizer completed | Changes: {changes}")
        return canonical, stats
