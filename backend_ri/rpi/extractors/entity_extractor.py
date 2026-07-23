"""
Master Entity Extractor Component for Phase 5 (Contact, Experience, Education, Skills, Project, Certification, Awards & Languages Intelligence Engine).
"""

import os
import json
import time
from typing import Dict, Any, List, Tuple
from ..models.layout import LayoutDocument
from ..models.section import ResumeSection
from ..models.contact import ContactIntelligence, ContactCompleteness
from ..models.experience import ExperienceIntelligence
from ..models.education import EducationIntelligence
from ..models.skills import SkillsIntelligence
from ..models.project import ProjectIntelligence
from ..models.certification import CertificationIntelligence
from ..models.awards import AwardsIntelligence
from ..models.languages import LanguageIntelligence
from .contact.contact_extractor import ContactExtractor
from .experience.experience_extractor import ExperienceExtractor
from .education.education_extractor import EducationExtractor
from .skills.skill_extractor import SkillExtractor
from .project.project_extractor import ProjectExtractor
from .certification.certification_extractor import CertificationExtractor
from .awards.award_extractor import AwardExtractor
from .languages.language_extractor import LanguageExtractor
from ..normalizers.contact_normalizer import ContactNormalizer
from ..normalizers.experience_normalizer import ExperienceNormalizer
from ..normalizers.education_normalizer import EducationNormalizer
from ..normalizers.skill_normalizer import SkillNormalizer
from ..normalizers.project_normalizer import ProjectNormalizer
from ..normalizers.certification_normalizer import CertificationNormalizer
from .awards.award_normalizer import AwardNormalizer
from .languages.language_extractor import LanguageNormalizer
from ..validators.contact_validator import ContactValidator
from ..validators.experience_validator import ExperienceValidator
from ..validators.education_validator import EducationValidator
from ..validators.skill_validator import SkillValidator
from ..validators.project_validator import ProjectValidator
from ..validators.certification_validator import CertificationValidator
from .awards.award_normalizer import AwardValidator
from .languages.language_extractor import LanguageValidator
from ..utils.logger import setup_logger

logger = setup_logger("RPI.EntityExtractor")

OUTPUT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "output", "rpi"))

class EntityExtractor:
    """Master Entity Extractor orchestrating Contact, Experience, Education, Skills, Project, Certification, Awards, and Language Intelligence."""

    def __init__(self) -> None:
        self.contact_extractor = ContactExtractor()
        self.experience_extractor = ExperienceExtractor()
        self.education_extractor = EducationExtractor()
        self.skill_extractor = SkillExtractor()
        self.project_extractor = ProjectExtractor()
        self.certification_extractor = CertificationExtractor()
        self.award_extractor = AwardExtractor()
        self.language_extractor = LanguageExtractor()

        self.contact_normalizer = ContactNormalizer()
        self.experience_normalizer = ExperienceNormalizer()
        self.education_normalizer = EducationNormalizer()
        self.skill_normalizer = SkillNormalizer()
        self.project_normalizer = ProjectNormalizer()
        self.certification_normalizer = CertificationNormalizer()
        self.award_normalizer = AwardNormalizer()
        self.language_normalizer = LanguageNormalizer()

        self.contact_validator = ContactValidator()
        self.experience_validator = ExperienceValidator()
        self.education_validator = EducationValidator()
        self.skill_validator = SkillValidator()
        self.project_validator = ProjectValidator()
        self.certification_validator = CertificationValidator()
        self.award_validator = AwardValidator()
        self.language_validator = LanguageValidator()

    def extract(self, layout_doc: LayoutDocument, sections: List[ResumeSection]) -> Tuple[ContactIntelligence, ExperienceIntelligence, EducationIntelligence, SkillsIntelligence, ProjectIntelligence, CertificationIntelligence, AwardsIntelligence, LanguageIntelligence]:
        logger.info(f"Phase 5 Entity Extraction (Contact, Experience, Education, Skills, Project, Certification, Awards, Languages) Started for: {layout_doc.file_path}")
        start_time = time.perf_counter()

        # Step 1: Contact
        contact = self.contact_extractor.extract(layout_doc, sections)
        norm_emails, email_dups = self.contact_normalizer.normalize_emails(contact.emails)
        norm_phones, phone_dups = self.contact_normalizer.normalize_phones(contact.phones)
        contact.emails = norm_emails
        contact.phones = norm_phones
        total_dups = email_dups + phone_dups

        contact.linkedin = self.contact_normalizer.normalize_url_entity(contact.linkedin)
        contact.github = self.contact_normalizer.normalize_url_entity(contact.github)
        contact.portfolio = self.contact_normalizer.normalize_url_entity(contact.portfolio)
        contact.website = self.contact_normalizer.normalize_url_entity(contact.website)
        contact.location = self.contact_normalizer.normalize_location(contact.location)

        contact_val = self.contact_validator.validate_contact_info(contact)

        avail = [f for f, present in [("Name", bool(contact.full_name)), ("Email", bool(contact.emails)), ("Phone", bool(contact.phones)), ("Location", bool(contact.location)), ("LinkedIn", bool(contact.linkedin)), ("GitHub", bool(contact.github))] if present]
        miss = [f for f in ["Name", "Email", "Phone", "Location", "LinkedIn", "GitHub"] if f not in avail]
        contact.completeness = ContactCompleteness(score=int((len(avail)/6.0)*100), available=avail, missing=miss)

        conf_list = [e.metadata.confidence for e in ([contact.full_name] + contact.emails + contact.phones) if e]
        avg_c = (sum(conf_list)/len(conf_list)) if conf_list else 0.50
        contact.confidence = round(max(0.10, avg_c - len(contact_val.get("warnings", []))*0.05), 2)

        # Step 2: Experience
        experience = self.experience_extractor.extract(layout_doc, sections)
        experience, exp_norm_changes = self.experience_normalizer.normalize(experience)
        exp_val = self.experience_validator.validate(experience)

        # Step 3: Education
        education = self.education_extractor.extract(layout_doc, sections)
        education, edu_norm_changes = self.education_normalizer.normalize(education)
        edu_val = self.education_validator.validate(education)

        # Step 4: Skills
        skills = self.skill_extractor.extract(layout_doc, sections, experience.total_experience_months)
        skills, skill_norm_changes = self.skill_normalizer.normalize(skills)
        skill_val = self.skill_validator.validate(skills)

        # Step 5: Projects
        projects = self.project_extractor.extract(layout_doc, sections, skills)
        projects, proj_norm_changes = self.project_normalizer.normalize(projects)
        proj_val = self.project_validator.validate(projects)

        # Step 6: Certifications
        certs = self.certification_extractor.extract(layout_doc, sections, skills)
        certs, cert_norm_changes = self.certification_normalizer.normalize(certs)
        cert_val = self.certification_validator.validate(certs)

        # Step 7: Awards
        awards = self.award_extractor.extract(layout_doc, sections)
        awards, award_norm_changes = self.award_normalizer.normalize(awards)
        award_val = self.award_validator.validate(awards)

        # Step 8: Languages
        languages = self.language_extractor.extract(layout_doc, sections)
        languages, lang_norm_changes = self.language_normalizer.normalize(languages)
        lang_val = self.language_validator.validate(languages)

        elapsed_ms = (time.perf_counter() - start_time) * 1000
        logger.info(f"Phase 5 Entity Extraction Completed | Experiences: {len(experience.experiences)} | Educations: {len(education.education_entries)} | Skills: {len(skills.skills)} | Projects: {len(projects.projects)} | Certs: {len(certs.certifications)} | Awards: {len(awards.awards)} | Languages: {len(languages.languages)} | Time: {elapsed_ms:.2f} ms")

        # Step 9: Export Consolidated phase_05.json
        self._export_phase_05_json(
            layout_doc, contact, experience, education, skills, projects, certs, awards, languages,
            contact_val, exp_val, edu_val, skill_val, proj_val, cert_val, award_val, lang_val,
            total_dups, exp_norm_changes + edu_norm_changes + skill_norm_changes + proj_norm_changes + cert_norm_changes + award_norm_changes + lang_norm_changes, elapsed_ms
        )

        return contact, experience, education, skills, projects, certs, awards, languages

    def _export_phase_05_json(
        self,
        layout_doc: LayoutDocument,
        contact: ContactIntelligence,
        experience: ExperienceIntelligence,
        education: EducationIntelligence,
        skills: SkillsIntelligence,
        projects: ProjectIntelligence,
        certs: CertificationIntelligence,
        awards: AwardsIntelligence,
        languages: LanguageIntelligence,
        contact_val: Dict[str, Any],
        exp_val: Dict[str, Any],
        edu_val: Dict[str, Any],
        skill_val: Dict[str, Any],
        proj_val: Dict[str, Any],
        cert_val: Dict[str, Any],
        award_val: Dict[str, Any],
        lang_val: Dict[str, Any],
        contact_dups: int,
        total_norm_changes: int,
        elapsed_ms: float,
    ) -> None:
        try:
            phases_dir = os.path.join(OUTPUT_DIR, "phases")
            os.makedirs(phases_dir, exist_ok=True)

            profiles_found = sum(1 for f in ["linkedin", "github", "portfolio", "website", "leetcode", "hackerrank", "medium", "twitter"] if getattr(contact, f) is not None)
            total_entities = (1 if contact.full_name else 0) + len(contact.emails) + len(contact.phones) + (1 if contact.location else 0) + profiles_found + len(contact.other_links) + len(experience.experiences) + len(education.education_entries) + len(skills.skills) + len(projects.projects) + len(certs.certifications) + len(awards.awards) + len(languages.languages)

            statistics = {
                "entities_found": total_entities,
                "emails_found": len(contact.emails),
                "phones_found": len(contact.phones),
                "locations_found": 1 if contact.location else 0,
                "profiles_found": profiles_found,
                "urls_found": profiles_found + len(contact.other_links),
                "experiences_found": len(experience.experiences),
                "total_experience_months": experience.total_experience_months,
                "total_experience_text": experience.total_experience_text,
                "education_entries_found": len(education.education_entries),
                "skills_found": len(skills.skills),
                "projects_found": len(projects.projects),
                "certifications_found": len(certs.certifications),
                "awards_found": len(awards.awards),
                "languages_found": len(languages.languages),
                "publications_found": len(awards.publications),
                "memberships_found": len(awards.memberships),
                "volunteer_entries_found": len(awards.volunteer_entries),
                "technical_skills": skills.skill_profile.technical_skills,
                "soft_skills": skills.skill_profile.soft_skills,
                "duplicates_removed": contact_dups,
            }

            validation = {
                "contact_validation": contact_val,
                "experience_validation": exp_val,
                "education_validation": edu_val,
                "skill_validation": skill_val,
                "project_validation": proj_val,
                "certification_validation": cert_val,
                "award_validation": award_val,
                "language_validation": lang_val,
                "is_valid": contact_val.get("is_valid", True) and exp_val.get("is_valid", True) and edu_val.get("is_valid", True) and skill_val.get("is_valid", True) and proj_val.get("is_valid", True) and cert_val.get("is_valid", True) and award_val.get("is_valid", True) and lang_val.get("is_valid", True),
            }

            diagnostics = {
                "warnings": contact_val.get("warnings", []) + exp_val.get("warnings", []) + edu_val.get("warnings", []) + skill_val.get("warnings", []) + proj_val.get("warnings", []) + cert_val.get("warnings", []) + award_val.get("warnings", []) + lang_val.get("warnings", []),
                "duplicates_removed": contact_dups,
                "invalid_urls": 0,
                "failed_patterns": 0,
                "validation_errors": len(contact_val.get("warnings", [])) + len(exp_val.get("warnings", [])) + len(edu_val.get("warnings", [])) + len(skill_val.get("warnings", [])) + len(proj_val.get("warnings", [])) + len(cert_val.get("warnings", [])) + len(award_val.get("warnings", [])) + len(lang_val.get("warnings", [])),
                "normalization_changes": contact_dups + len(contact.emails) + len(contact.phones) + total_norm_changes,
                "confidence_calculation": {
                    "contact_confidence": contact.confidence,
                    "experience_confidence": experience.overall_confidence,
                    "education_confidence": education.overall_confidence,
                    "skills_confidence": skills.overall_confidence,
                    "project_confidence": projects.overall_confidence,
                    "certification_confidence": certs.overall_confidence,
                    "awards_confidence": awards.overall_confidence,
                    "language_confidence": languages.overall_confidence,
                }
            }

            phase_05_content = {
                "pipeline_metadata": {
                    "phase": "Phase 5 - Entity Extraction Engine (Contact, Experience, Education, Skills, Project, Certification, Awards, Languages)",
                    "file_path": layout_doc.file_path,
                    "processing_time_ms": round(elapsed_ms, 2),
                },
                "statistics": statistics,
                "contact_intelligence": contact.to_dict(),
                "experience_intelligence": experience.to_dict(),
                "education_intelligence": education.to_dict(),
                "skills_intelligence": skills.to_dict(),
                "project_intelligence": projects.to_dict(),
                "certification_intelligence": certs.to_dict(),
                "awards_intelligence": awards.to_dict(),
                "language_intelligence": languages.to_dict(),
                "validation": validation,
                "diagnostics": diagnostics,
            }

            with open(os.path.join(phases_dir, "phase_05.json"), "w", encoding="utf-8") as f:
                json.dump(phase_05_content, f, indent=2, ensure_ascii=False)

            logger.info("Successfully exported phases/phase_05.json in accordance with Strict Production Output Policy")
        except Exception as e:
            logger.warning(f"Failed to export phase_05.json: {str(e)}")
