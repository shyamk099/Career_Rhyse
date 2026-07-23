"""
Master Modular EducationExtractor Component for Phase 5.3.
Orchestrates candidate boundary splitting, sub-extractors, and EducationTimeline metrics.
"""

import os
import json
from typing import List, Dict, Any, Optional
from ...models.layout import LayoutDocument, TextBlock
from ...models.section import ResumeSection
from ...models.education import EducationIntelligence, EducationEntry, EducationTimeline, EducationCandidate
from ...models.extraction import BaseExtractedEntity, ExtractionMetadata
from .education_entry_splitter import EducationEntrySplitter
from .institution_extractor import InstitutionExtractor, DegreeExtractor
from .education_detail_extractor import SpecializationExtractor, EducationDateExtractor, GradeExtractor, HonorExtractor
from ...utils.logger import setup_logger

logger = setup_logger("RPI.EducationExtractor")

RESOURCES_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "resources"))

class EducationExtractor:
    """Orchestrates Phase 5.3 Education Intelligence Engine."""

    def __init__(self) -> None:
        degrees_dict = self._load_json("degree_dictionary.json").get("degree_aliases", {})
        specializations = self._load_json("specialization_dictionary.json").get("specializations", [])
        inst_keywords = self._load_json("institution_keywords.json")
        pat = self._load_json("education_patterns.json")
        honors_list = pat.get("honors", [])

        self.splitter = EducationEntrySplitter()
        self.inst_extractor = InstitutionExtractor(inst_keywords)
        self.degree_extractor = DegreeExtractor(degrees_dict)
        self.spec_extractor = SpecializationExtractor(specializations)
        self.date_extractor = EducationDateExtractor()
        self.grade_extractor = GradeExtractor()
        self.honor_extractor = HonorExtractor(honors_list)

    def _load_json(self, filename: str) -> Any:
        try:
            path = os.path.join(RESOURCES_DIR, filename)
            if os.path.exists(path):
                with open(path, "r", encoding="utf-8") as f:
                    return json.load(f)
        except Exception as e:
            logger.warning(f"Failed to load resource {filename}: {str(e)}")
        return {}

    def extract(self, layout_doc: LayoutDocument, sections: List[ResumeSection]) -> EducationIntelligence:
        logger.info(f"EducationExtractor processing education sections for: {layout_doc.file_path}")

        edu_sec_ids = [s.section_id for s in sections if s.section_type == "EDUCATION"]
        target_blocks: List[TextBlock] = []

        for page in layout_doc.pages:
            for b in page.blocks:
                if any(b.block_id in s.block_ids for s in sections if s.section_id in edu_sec_ids):
                    target_blocks.append(b)

        if not target_blocks:
            return EducationIntelligence()

        candidates: List[EducationCandidate] = self.splitter.split_into_candidates(target_blocks)
        entries: List[EducationEntry] = []
        tot_months = 0

        for idx, cand in enumerate(candidates, start=1):
            c_text = cand.raw_text

            inst = self.inst_extractor.extract_institution(c_text, idx)
            degree = self.degree_extractor.extract_degree(c_text, idx)
            spec = self.spec_extractor.extract_specialization(c_text, idx)
            start_d, end_d, is_curr, dur_m = self.date_extractor.extract_dates(c_text, idx)
            grade = self.grade_extractor.extract_grade(c_text)
            honors = self.honor_extractor.extract_honors(c_text, idx)

            emp_type = BaseExtractedEntity(
                entity_id=f"edu_type_{idx:03d}",
                value="Full Time",
                raw="Full Time",
                normalized_value="Full Time",
                metadata=ExtractionMetadata(confidence=0.95, source="rule_engine", extractor="EducationTypeClassifier"),
            )

            entry = EducationEntry(
                education_id=f"edu_entry_{idx:03d}",
                institution=inst,
                degree=degree,
                specialization=spec,
                education_type=emp_type,
                start_date=start_d,
                end_date=end_d,
                is_current=is_curr,
                duration_months=dur_m,
                grade=grade,
                honors=honors,
                raw_text=c_text,
                confidence=cand.confidence,
            )

            entries.append(entry)
            tot_months += dur_m

        # Compute Timeline
        highest = entries[0].degree.value if (entries and entries[0].degree) else None
        latest = entries[0].institution.value if (entries and entries[0].institution) else None
        earliest = entries[-1].institution.value if (entries and entries[-1].institution) else None

        timeline = EducationTimeline(
            entries=[e.to_dict() for e in entries],
            highest_degree=highest,
            latest_education=latest,
            earliest_education=earliest,
            total_education_duration_months=tot_months,
            current_education=latest if (entries and entries[0].is_current) else None,
        )

        avg_conf = (sum(e.confidence for e in entries) / len(entries)) if entries else 1.0

        return EducationIntelligence(
            education_entries=entries,
            timeline=timeline,
            overall_confidence=round(avg_conf, 2),
        )
