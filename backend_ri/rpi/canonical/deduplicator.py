"""
Deduplicator – Phase 6 Canonical Resume Engine.

Detects and merges duplicate entities that appear across multiple sections
(e.g., 'Python' in Skills + Experience + Projects).

Does NOT mutate Phase 5 intelligence objects.
Returns a flat entity index grouped by type.
"""

from typing import Dict, Any, List, Tuple
from ..models.resume_document import ResumeDocument
from ..utils.logger import setup_logger

logger = setup_logger("RPI.Deduplicator")


class Deduplicator:
    """
    Cross-section entity deduplication.

    Merges duplicate entities detected across Phase 5 intelligence objects.
    Returns a deduplicated entity index and deduplication statistics.
    """

    def run(self, resume_doc: ResumeDocument) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        """
        Runs deduplication across all Phase 5 intelligence objects.

        Returns:
            entity_index: Dict of deduplicated entity lists by type.
            stats: Deduplication statistics (counts, merges).
        """
        logger.debug("Deduplicator running cross-section entity deduplication")

        skills_index, skill_merges = self._deduplicate_skills(resume_doc)
        exp_index = self._collect_experiences(resume_doc)
        edu_index = self._collect_education(resume_doc)
        cert_index = self._collect_certifications(resume_doc)
        proj_index = self._collect_projects(resume_doc)
        award_index = self._collect_awards(resume_doc)
        lang_index = self._collect_languages(resume_doc)

        entity_index = {
            "skills": skills_index,
            "experiences": exp_index,
            "education": edu_index,
            "certifications": cert_index,
            "projects": proj_index,
            "awards": award_index,
            "languages": lang_index,
        }

        stats = {
            "skill_duplicates_merged": skill_merges,
            "total_unique_skills": len(skills_index),
            "total_experiences": len(exp_index),
            "total_education_entries": len(edu_index),
            "total_certifications": len(cert_index),
            "total_projects": len(proj_index),
            "total_awards": len(award_index),
            "total_languages": len(lang_index),
        }

        logger.debug(f"Deduplicator completed | Skill merges: {skill_merges}")
        return entity_index, stats

    def _deduplicate_skills(self, resume_doc: ResumeDocument) -> Tuple[List[Dict[str, Any]], int]:
        """Merges skills with identical normalized names across source locations."""
        if not resume_doc.skills_intelligence:
            return [], 0

        seen: Dict[str, Dict[str, Any]] = {}
        merges = 0

        for skill in resume_doc.skills_intelligence.skills:
            key = skill.normalized_skill.strip().lower()
            if key in seen:
                # Merge source locations
                existing_sources = seen[key].get("source_locations", [])
                for src in skill.source_locations:
                    if src not in existing_sources:
                        existing_sources.append(src)
                seen[key]["source_locations"] = existing_sources
                seen[key]["mentioned_count"] = seen[key].get("mentioned_count", 1) + 1
                merges += 1
            else:
                seen[key] = {
                    "skill_id": skill.skill_id,
                    "skill_name": skill.skill_name,
                    "normalized_skill": skill.normalized_skill,
                    "category": skill.category,
                    "subcategory": skill.subcategory,
                    "proficiency": skill.proficiency,
                    "inferred_years": skill.inferred_years,
                    "mentioned_count": skill.mentioned_count,
                    "confidence": skill.confidence,
                    "source_locations": list(skill.source_locations),
                }

        return list(seen.values()), merges

    def _collect_experiences(self, resume_doc: ResumeDocument) -> List[Dict[str, Any]]:
        """Returns serialized experience entries."""
        if not resume_doc.experience_intelligence:
            return []
        result = []
        for exp in resume_doc.experience_intelligence.experiences:
            entry = {
                "experience_id": exp.experience_id,
                "company": exp.company.value if exp.company else None,
                "designation": exp.designation.value if exp.designation else None,
                "start_date": exp.start_date.value if exp.start_date else None,
                "end_date": exp.end_date.value if exp.end_date else None,
                "is_current": exp.is_current,
                "duration_months": exp.duration_months,
                "duration_text": exp.duration_text,
                "technologies": exp.technologies,
                "responsibilities": exp.responsibilities,
                "achievements": exp.achievements,
                "employment_type": exp.employment_type.value if exp.employment_type else None,
                "confidence": exp.confidence,
            }
            result.append(entry)
        return result

    def _collect_education(self, resume_doc: ResumeDocument) -> List[Dict[str, Any]]:
        """Returns serialized education entries."""
        if not resume_doc.education_intelligence:
            return []
        result = []
        for edu in resume_doc.education_intelligence.education_entries:
            entry = {
                "education_id": edu.education_id,
                "institution": edu.institution.value if edu.institution else None,
                "degree": edu.degree.value if edu.degree else None,
                "specialization": edu.specialization.value if edu.specialization else None,
                "start_date": edu.start_date.value if edu.start_date else None,
                "end_date": edu.end_date.value if edu.end_date else None,
                "is_current": edu.is_current,
                "grade": edu.grade.grade_value if edu.grade else None,
                "honors": [h.value if hasattr(h, "value") else str(h) for h in edu.honors] if edu.honors else [],
                "confidence": edu.confidence,
            }
            result.append(entry)
        return result

    def _collect_certifications(self, resume_doc: ResumeDocument) -> List[Dict[str, Any]]:
        """Returns serialized certification entries."""
        if not resume_doc.certification_intelligence:
            return []
        result = []
        for cert in resume_doc.certification_intelligence.certifications:
            entry = {
                "certification_id": cert.certification_id,
                "certification_name": cert.certification_name.value if cert.certification_name else None,
                "issuing_organization": cert.issuing_organization.value if cert.issuing_organization else None,
                "issue_date": cert.issue_date.value if cert.issue_date else None,
                "expiry_date": cert.expiry_date.value if cert.expiry_date else None,
                "never_expires": cert.never_expires,
                "verification_status": cert.verification_status,
                "certification_category": cert.certification_category.value if cert.certification_category else None,
                "skills": cert.skills,
                "confidence": cert.confidence,
            }
            result.append(entry)
        return result

    def _collect_projects(self, resume_doc: ResumeDocument) -> List[Dict[str, Any]]:
        """Returns serialized project entries."""
        if not resume_doc.project_intelligence:
            return []
        result = []
        for proj in resume_doc.project_intelligence.projects:
            entry = {
                "project_id": proj.project_id,
                "project_name": proj.project_name.value if proj.project_name else None,
                "project_type": proj.project_type,
                "organization": proj.organization.value if proj.organization else None,
                "technologies": proj.technologies,
                "role": proj.role.value if proj.role else None,
                "domain": proj.domain,
                "confidence": proj.confidence,
            }
            result.append(entry)
        return result

    def _collect_awards(self, resume_doc: ResumeDocument) -> List[Dict[str, Any]]:
        """Returns serialized award entries."""
        if not resume_doc.awards_intelligence:
            return []
        result = []
        for award in resume_doc.awards_intelligence.awards:
            result.append({
                "award_id": award.award_id,
                "award_name": award.award_name.value if award.award_name else None,
                "issuing_organization": award.issuing_organization.value if award.issuing_organization else None,
                "issue_date": award.issue_date.value if award.issue_date else None,
                "category": award.award_category.value if award.award_category else None,
                "confidence": award.confidence,
            })
        return result

    def _collect_languages(self, resume_doc: ResumeDocument) -> List[Dict[str, Any]]:
        """Returns serialized language entries."""
        if not resume_doc.language_intelligence:
            return []
        result = []
        for lang in resume_doc.language_intelligence.languages:
            result.append({
                "language_id": lang.language_id,
                "language_name": lang.language_name.value if lang.language_name else None,
                "overall_proficiency": lang.overall_proficiency,
                "is_native": lang.is_native,
                "confidence": lang.confidence,
            })
        return result
