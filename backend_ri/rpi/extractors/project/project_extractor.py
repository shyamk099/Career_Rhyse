"""
Master Modular ProjectExtractor Component for Phase 5.5.
Orchestrates candidate building, sub-extractors, ProjectTimeline, and ProjectProfile generation.
"""

import os
import json
from typing import List, Dict, Any, Optional
from ...models.layout import LayoutDocument, TextBlock
from ...models.section import ResumeSection
from ...models.skills import SkillsIntelligence
from ...models.project import ProjectIntelligence, ProjectEntry, ProjectTimeline, ProjectProfile, ProjectCandidate
from .project_candidate_builder import ProjectCandidateBuilder
from .project_detail_extractor import (
    ProjectNameExtractor,
    ProjectRoleExtractor,
    ProjectDateExtractor,
    ProjectTechnologyExtractor,
    ProjectDomainClassifier,
    ProjectTypeClassifier,
    ProjectLinkExtractor,
)
from ...utils.logger import setup_logger

logger = setup_logger("RPI.ProjectExtractor")

RESOURCES_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "resources"))

ACHIEVEMENT_KEYWORDS = ["improved", "reduced", "built", "optimized", "increased", "awarded", "delivered", "achieved"]

class ProjectExtractor:
    """Orchestrates Phase 5.5 Project Intelligence Engine."""

    def __init__(self) -> None:
        self.candidate_builder = ProjectCandidateBuilder()
        self.name_extractor = ProjectNameExtractor()
        self.role_extractor = ProjectRoleExtractor()
        self.date_extractor = ProjectDateExtractor()
        self.tech_extractor = ProjectTechnologyExtractor()

        domains = self._load_json("project_domains.json")
        p_types = self._load_json("project_types.json")

        self.domain_classifier = ProjectDomainClassifier(domains)
        self.type_classifier = ProjectTypeClassifier(p_types)
        self.link_extractor = ProjectLinkExtractor()

    def _load_json(self, filename: str) -> Any:
        try:
            path = os.path.join(RESOURCES_DIR, filename)
            if os.path.exists(path):
                with open(path, "r", encoding="utf-8") as f:
                    return json.load(f)
        except Exception as e:
            logger.warning(f"Failed to load resource {filename}: {str(e)}")
        return {}

    def extract(self, layout_doc: LayoutDocument, sections: List[ResumeSection], skills_intel: Optional[SkillsIntelligence] = None) -> ProjectIntelligence:
        logger.info(f"ProjectExtractor processing projects for: {layout_doc.file_path}")

        proj_sec_ids = [s.section_id for s in sections if s.section_type in ("PROJECTS", "ACADEMIC_PROJECTS")]
        target_blocks: List[TextBlock] = []

        for page in layout_doc.pages:
            for b in page.blocks:
                if any(b.block_id in s.block_ids for s in sections if s.section_id in proj_sec_ids):
                    target_blocks.append(b)

        if not target_blocks:
            return ProjectIntelligence()

        candidates: List[ProjectCandidate] = self.candidate_builder.split_into_candidates(target_blocks, "PROJECTS")
        entries: List[ProjectEntry] = []

        for idx, cand in enumerate(candidates, start=1):
            c_text = cand.raw_text

            p_name = self.name_extractor.extract_name(c_text, idx)
            p_role = self.role_extractor.extract_role(c_text, idx)
            start_d, end_d, is_curr, dur_m = self.date_extractor.extract_dates(c_text, idx)
            techs = self.tech_extractor.extract_technologies(c_text, idx, skills_intel)
            p_domain = self.domain_classifier.classify_domain(c_text, idx)
            p_type = self.type_classifier.classify_type(c_text, cand.section, idx)
            gh_url, live_url = self.link_extractor.extract_links(c_text, idx)

            # Separate bullets into Responsibilities and Achievements
            resp_list: List[str] = []
            achieve_list: List[str] = []

            for line in c_text.splitlines():
                line_str = line.strip("•·- *").strip()
                if not line_str or len(line_str) < 5:
                    continue
                lower = line_str.lower()
                if any(kw in lower for kw in ACHIEVEMENT_KEYWORDS):
                    achieve_list.append(line_str)
                else:
                    resp_list.append(line_str)

            entry = ProjectEntry(
                project_id=f"proj_entry_{idx:03d}",
                project_name=p_name,
                normalized_name=p_name.normalized_value if p_name else f"Project #{idx}",
                project_type=p_type,
                domain=p_domain,
                role=p_role,
                description=c_text,
                technologies=techs,
                start_date=start_d,
                end_date=end_d,
                duration_months=dur_m,
                is_current=is_curr,
                github_url=gh_url,
                live_url=live_url,
                responsibilities=resp_list,
                achievements=achieve_list,
                confidence=cand.confidence,
            )
            entries.append(entry)

        # Timeline & Profile Metrics
        prof_count = sum(1 for e in entries if e.project_type and e.project_type.value == "Professional Project")
        acad_count = sum(1 for e in entries if e.project_type and e.project_type.value == "Academic Project")
        pers_count = sum(1 for e in entries if e.project_type and e.project_type.value == "Personal Project")
        gh_count = sum(1 for e in entries if e.github_url)

        timeline = ProjectTimeline(
            entries=[e.to_dict() for e in entries],
            total_projects=len(entries),
            professional_projects=prof_count,
            academic_projects=acad_count,
            personal_projects=pers_count,
            current_projects=sum(1 for e in entries if e.is_current),
            latest_project=entries[0].normalized_name if entries else None,
            earliest_project=entries[-1].normalized_name if entries else None,
        )

        all_techs = list(dict.fromkeys([t.value for e in entries for t in e.technologies]))
        all_doms = list(dict.fromkeys([e.domain.value for e in entries if e.domain]))

        profile = ProjectProfile(
            total_projects=len(entries),
            domains=all_doms,
            technologies=all_techs,
            project_types=list(dict.fromkeys([e.project_type.value for e in entries if e.project_type])),
            most_used_technologies=all_techs[:5],
            primary_project_domain=all_doms[0] if all_doms else "General Software Engineering",
            github_projects=gh_count,
            open_source_projects=sum(1 for e in entries if e.project_type and e.project_type.value == "Open Source Project"),
        )

        avg_conf = (sum(e.confidence for e in entries) / len(entries)) if entries else 1.0

        return ProjectIntelligence(
            projects=entries,
            timeline=timeline,
            project_profile=profile,
            overall_confidence=round(avg_conf, 2),
        )
