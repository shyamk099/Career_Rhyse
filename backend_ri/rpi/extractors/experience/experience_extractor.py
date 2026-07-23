"""
Master Modular ExperienceExtractor Component for Phase 5.2.
Implements candidate boundary splitting (ExperienceCandidate -> ExperienceEntry) and Timeline calculation.
"""

import os
import json
from typing import List, Dict, Any
from ...models.layout import LayoutDocument, TextBlock
from ...models.section import ResumeSection
from ...models.experience import ExperienceIntelligence, ExperienceEntry, ExperienceTimeline, ExperienceCandidate
from ...models.extraction import BaseExtractedEntity, ExtractionMetadata
from .experience_entry_splitter import ExperienceEntrySplitter
from .company_extractor import CompanyExtractor
from .designation_extractor import DesignationExtractor
from .employment_date_extractor import EmploymentDateExtractor
from .experience_detail_extractor import ExperienceDetailExtractor
from ...utils.logger import setup_logger

logger = setup_logger("RPI.ExperienceExtractor")

RESOURCES_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "resources"))

class ExperienceExtractor:
    """Orchestrates Phase 5.2 Experience Intelligence Parsing."""

    def __init__(self) -> None:
        designations = self._load_json("designations.json")
        tech_dict = self._load_json("technology_dictionary.json")
        company_kw = self._load_json("company_keywords.json")

        self.entry_splitter = ExperienceEntrySplitter()
        self.company_extractor = CompanyExtractor(company_kw)
        self.designation_extractor = DesignationExtractor(designations)
        self.date_extractor = EmploymentDateExtractor()
        self.detail_extractor = ExperienceDetailExtractor(tech_dict)

    def _load_json(self, filename: str) -> List[Any]:
        try:
            path = os.path.join(RESOURCES_DIR, filename)
            if os.path.exists(path):
                with open(path, "r", encoding="utf-8") as f:
                    return json.load(f)
        except Exception as e:
            logger.warning(f"Failed to load resource {filename}: {str(e)}")
        return []

    def extract(self, layout_doc: LayoutDocument, sections: List[ResumeSection]) -> ExperienceIntelligence:
        logger.info(f"ExperienceExtractor processing experience sections for: {layout_doc.file_path}")

        exp_sec_ids = [s.section_id for s in sections if s.section_type == "EXPERIENCE"]
        target_blocks: List[TextBlock] = []

        for page in layout_doc.pages:
            for b in page.blocks:
                if any(b.block_id in s.block_ids for s in sections if s.section_id in exp_sec_ids):
                    target_blocks.append(b)

        if not target_blocks:
            return ExperienceIntelligence()

        # Step 1: Experience Entry Splitter (Experience Section -> ExperienceCandidates)
        candidates: List[ExperienceCandidate] = self.entry_splitter.split_into_candidates(target_blocks)

        entries: List[ExperienceEntry] = []
        total_months = 0
        current_company_name = None

        # Step 2: Extract details per ExperienceCandidate
        for idx, cand in enumerate(candidates, start=1):
            c_text = cand.raw_text

            company = self.company_extractor.extract_company(c_text, idx)
            designation = self.designation_extractor.extract_designation(c_text, idx)
            start_date, end_date, is_current, months, dur_text = self.date_extractor.extract_dates_and_duration(c_text, idx)
            techs = self.detail_extractor.extract_technologies(c_text, idx)
            responsibilities, achievements = self.detail_extractor.extract_bullets(c_text)

            if is_current and company:
                current_company_name = company.value

            emp_type = BaseExtractedEntity(
                entity_id=f"exp_emp_type_{idx:03d}",
                value="Full Time" if "intern" not in c_text.lower() and "contract" not in c_text.lower() else ("Internship" if "intern" in c_text.lower() else "Contract"),
                raw="Full Time",
                normalized_value="Full Time",
                metadata=ExtractionMetadata(confidence=0.90, source="rule_engine", extractor="EmploymentTypeClassifier"),
            )

            exp_entry = ExperienceEntry(
                experience_id=f"exp_entry_{idx:03d}",
                company=company,
                designation=designation,
                employment_type=emp_type,
                start_date=start_date,
                end_date=end_date,
                is_current=is_current,
                duration_months=months,
                duration_text=dur_text,
                technologies=techs,
                responsibilities=responsibilities,
                achievements=achievements,
                raw_text=c_text,
                confidence=cand.confidence,
            )

            entries.append(exp_entry)
            total_months += months

        # Step 3: Compute Experience Timeline
        tot_yrs = total_months // 12
        tot_rem = total_months % 12
        tot_text = f"{tot_yrs} yrs {tot_rem} mos" if tot_yrs > 0 else f"{tot_rem} mos"

        timeline = ExperienceTimeline(
            total_experience_months=total_months,
            total_experience_text=tot_text,
            current_company=current_company_name,
            career_gaps=[],
            overlapping_jobs=[],
        )

        avg_conf = (sum(e.confidence for e in entries) / len(entries)) if entries else 1.0

        return ExperienceIntelligence(
            experiences=entries,
            timeline=timeline,
            total_experience_months=total_months,
            total_experience_text=tot_text,
            overall_confidence=round(avg_conf, 2),
        )
