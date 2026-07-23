"""
CandidateProfileBuilder – Phase 6 Canonical Resume Engine.

Builds the authoritative CandidateProfile from ContactIntelligence
and ExperienceIntelligence.
"""

import hashlib
from typing import Optional
from ..models.resume_document import ResumeDocument
from ..models.canonical import CandidateProfile
from ..utils.logger import setup_logger

logger = setup_logger("RPI.CandidateProfileBuilder")


class CandidateProfileBuilder:
    """Builds CandidateProfile from Phase 5 contact and experience intelligence."""

    def build(self, resume_doc: ResumeDocument) -> CandidateProfile:
        """
        Constructs authoritative CandidateProfile.

        Args:
            resume_doc: Populated ResumeDocument from Phase 5.

        Returns:
            CandidateProfile with all fields populated from best available data.
        """
        logger.debug("CandidateProfileBuilder building candidate profile")

        contact = resume_doc.contact_intelligence
        experience = resume_doc.experience_intelligence

        # Full Name
        full_name = ""
        if contact and contact.full_name:
            full_name = contact.full_name.value or ""

        # Primary Email (first validated)
        email = ""
        if contact and contact.emails:
            email = contact.emails[0].normalized_value or contact.emails[0].value or ""

        # Primary Phone (first validated, E.164 preferred)
        phone = ""
        if contact and contact.phones:
            phone = contact.phones[0].normalized_value or contact.phones[0].value or ""

        # Location
        city = state = country = postal_code = None
        if contact and contact.location:
            loc = contact.location
            city = getattr(loc, "city", None)
            state = getattr(loc, "state", None)
            country = getattr(loc, "country", None)
            postal_code = getattr(loc, "postal_code", None)

        # Social Links
        linkedin_url = None
        github_url = None
        portfolio_url = None
        if contact:
            if contact.linkedin:
                linkedin_url = contact.linkedin.value if hasattr(contact.linkedin, "value") else str(contact.linkedin)
            if contact.github:
                github_url = contact.github.value if hasattr(contact.github, "value") else str(contact.github)
            if contact.portfolio:
                portfolio_url = contact.portfolio.value if hasattr(contact.portfolio, "value") else str(contact.portfolio)

        # Headline (designation at company, or name only)
        headline = self._build_headline(full_name, experience)

        # Summary from SUMMARY/OBJECTIVE section (stored in raw_text of contact or sections)
        summary = self._extract_summary(resume_doc)

        # Stable candidate_id from SHA-256 of email + name
        candidate_id = self._generate_candidate_id(email, full_name)

        profile = CandidateProfile(
            candidate_id=candidate_id,
            full_name=full_name,
            email=email,
            phone=phone,
            city=city,
            state=state,
            country=country,
            postal_code=postal_code,
            headline=headline,
            summary=summary,
            linkedin_url=linkedin_url,
            github_url=github_url,
            portfolio_url=portfolio_url,
        )

        logger.debug(f"CandidateProfileBuilder built profile for: {full_name or 'Unknown'}")
        return profile

    def _build_headline(self, full_name: str, experience) -> str:
        """Derives professional headline from current role."""
        if not experience or not experience.experiences:
            return full_name

        # Find current experience
        current = next((e for e in experience.experiences if e.is_current), None)
        if not current:
            current = experience.experiences[0]

        designation = current.designation.value if current.designation else None
        company = current.company.value if current.company else None

        if designation and company:
            return f"{designation} at {company}"
        elif designation:
            return designation
        elif company:
            return f"Professional at {company}"
        return full_name

    def _extract_summary(self, resume_doc: ResumeDocument) -> Optional[str]:
        """Extracts raw summary text from SUMMARY/OBJECTIVE section if present."""
        if not resume_doc.sections:
            return None
        for section in resume_doc.sections:
            label = getattr(section, "label", "") or ""
            if any(kw in label.upper() for kw in ["SUMMARY", "OBJECTIVE", "PROFILE", "ABOUT"]):
                raw = getattr(section, "raw_text", None)
                if raw:
                    # Remove section heading line
                    lines = [l.strip() for l in raw.splitlines() if l.strip()]
                    body_lines = [l for l in lines if l.upper() not in ["SUMMARY", "OBJECTIVE", "PROFILE", "ABOUT ME", "PROFESSIONAL SUMMARY"]]
                    if body_lines:
                        return " ".join(body_lines)
        return None

    def _generate_candidate_id(self, email: str, full_name: str) -> str:
        """Generates stable candidate_id from SHA-256 of email + full_name."""
        raw = f"{email.lower().strip()}:{full_name.lower().strip()}"
        return "cand_" + hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]
