"""
CrossReferenceResolver – Phase 6 Canonical Resume Engine.

Links entities across intelligence objects using stable IDs.

Does NOT mutate Phase 5 objects. Builds a separate CrossReference
mapping that lives exclusively in the CanonicalResume.
"""

from typing import Dict, Any, List
from ..models.resume_document import ResumeDocument
from ..models.canonical import CrossReference
from ..utils.logger import setup_logger

logger = setup_logger("RPI.CrossReferenceResolver")


class CrossReferenceResolver:
    """
    Resolves cross-entity references across Phase 5 intelligence objects.

    Produces a CrossReference object mapping:
      skill_id → [experience_ids]
      skill_id → [project_ids]
      skill_id → [certification_ids]
      experience_id → [skill_ids]
      project_id → [skill_ids]
      certification_id → [skill_ids]
    """

    def resolve(self, entity_index: Dict[str, Any], resume_doc: ResumeDocument) -> CrossReference:
        """
        Resolves cross-references from deduplicated entity index.

        Args:
            entity_index: Deduplicated entity index from Deduplicator.
            resume_doc: Populated ResumeDocument from Phase 5.

        Returns:
            CrossReference object with all resolved mappings.
        """
        logger.debug("CrossReferenceResolver resolving entity cross-references")

        skill_to_experience: Dict[str, List[str]] = {}
        skill_to_projects: Dict[str, List[str]] = {}
        skill_to_certifications: Dict[str, List[str]] = {}
        experience_to_skills: Dict[str, List[str]] = {}
        project_to_skills: Dict[str, List[str]] = {}
        certification_to_skills: Dict[str, List[str]] = {}

        # Build skill lookup by normalized name → skill_id
        skill_lookup: Dict[str, str] = {}
        if resume_doc.skills_intelligence:
            for skill in resume_doc.skills_intelligence.skills:
                key = skill.normalized_skill.strip().lower()
                skill_lookup[key] = skill.skill_id

        # Cross-reference: Experience → Skills (via technology text matching)
        if resume_doc.experience_intelligence:
            for exp in resume_doc.experience_intelligence.experiences:
                matched_skill_ids: List[str] = []

                # Match technologies mentioned in experience
                for tech in exp.technologies:
                    tech_str = tech.value if hasattr(tech, "value") and tech.value else (str(tech) if tech else "")
                    tech_key = tech_str.strip().lower()
                    if not tech_key:
                        continue
                    sid = skill_lookup.get(tech_key)
                    if sid:
                        matched_skill_ids.append(sid)
                        skill_to_experience.setdefault(sid, [])
                        if exp.experience_id not in skill_to_experience[sid]:
                            skill_to_experience[sid].append(exp.experience_id)

                # Match skills mentioned in responsibilities (text scan)
                resp_text = " ".join(exp.responsibilities).lower()
                for skill_key, sid in skill_lookup.items():
                    if skill_key in resp_text:
                        if sid not in matched_skill_ids:
                            matched_skill_ids.append(sid)
                        skill_to_experience.setdefault(sid, [])
                        if exp.experience_id not in skill_to_experience[sid]:
                            skill_to_experience[sid].append(exp.experience_id)

                if matched_skill_ids:
                    experience_to_skills[exp.experience_id] = matched_skill_ids

        # Cross-reference: Projects → Skills (via SkillReference objects or strings)
        if resume_doc.project_intelligence:
            for proj in resume_doc.project_intelligence.projects:
                matched_skill_ids: List[str] = []

                for skill_ref in proj.technologies:
                    if isinstance(skill_ref, dict):
                        tech_str = skill_ref.get("skill_name", "")
                    elif hasattr(skill_ref, "value"):
                        tech_str = skill_ref.value or ""
                    else:
                        tech_str = str(skill_ref) if skill_ref else ""
                    
                    tech_key = tech_str.strip().lower()
                    if not tech_key:
                        continue
                    sid = skill_lookup.get(tech_key)
                    if sid:
                        matched_skill_ids.append(sid)
                        skill_to_projects.setdefault(sid, [])
                        if proj.project_id not in skill_to_projects[sid]:
                            skill_to_projects[sid].append(proj.project_id)

                if matched_skill_ids:
                    project_to_skills[proj.project_id] = matched_skill_ids

        # Cross-reference: Certifications → Skills (via SkillReference objects from Phase 5.6)
        if resume_doc.certification_intelligence:
            for cert in resume_doc.certification_intelligence.certifications:
                matched_skill_ids: List[str] = []

                for skill_ref in cert.skills:
                    if isinstance(skill_ref, dict):
                        sid = skill_ref.get("skill_id")
                        if sid:
                            matched_skill_ids.append(sid)
                            skill_to_certifications.setdefault(sid, [])
                            if cert.certification_id not in skill_to_certifications[sid]:
                                skill_to_certifications[sid].append(cert.certification_id)

                if matched_skill_ids:
                    certification_to_skills[cert.certification_id] = matched_skill_ids

        cross_ref = CrossReference(
            skill_to_experience=skill_to_experience,
            skill_to_projects=skill_to_projects,
            skill_to_certifications=skill_to_certifications,
            experience_to_skills=experience_to_skills,
            project_to_skills=project_to_skills,
            certification_to_skills=certification_to_skills,
        )

        total_links = (
            sum(len(v) for v in skill_to_experience.values()) +
            sum(len(v) for v in skill_to_projects.values()) +
            sum(len(v) for v in skill_to_certifications.values())
        )
        logger.debug(f"CrossReferenceResolver resolved {total_links} cross-entity links")

        return cross_ref
