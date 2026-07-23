"""
Specialized Specialization, Date, Grade, Honor, and Education Type Extractors.
"""

import re
from typing import List, Dict, Any, Optional, Tuple
from ...models.extraction import BaseExtractedEntity, ExtractionMetadata
from ...models.education import GradeInfo

MONTH_MAP = {
    "jan": "01", "feb": "02", "mar": "03", "apr": "04", "may": "05", "jun": "06",
    "jul": "07", "aug": "08", "sep": "09", "oct": "10", "nov": "11", "dec": "12"
}

YEAR_RANGE_REGEX = r"\b(20\d{2}|19\d{2})\s*(?:to|-|–|—|\s)\s*(present|current|expected\s+20\d{2}|20\d{2}|19\d{2})\b"

class SpecializationExtractor:
    """Extracts field of study/specialization."""

    def __init__(self, specializations: List[str]) -> None:
        self.specializations = specializations

    def extract_specialization(self, block_text: str, idx: int) -> Optional[BaseExtractedEntity]:
        lower_text = block_text.lower()
        for spec in self.specializations:
            pat = r"\b" + re.escape(spec.lower()) + r"\b"
            if re.search(pat, lower_text):
                meta = ExtractionMetadata(confidence=0.95, source="dictionary", extractor="SpecializationExtractor")
                return BaseExtractedEntity(
                    entity_id=f"edu_specialization_{idx:03d}",
                    value=spec.title(),
                    raw=spec,
                    normalized_value=spec.title(),
                    metadata=meta,
                )
        return None

class EducationDateExtractor:
    """Extracts education start/end dates and calculates duration."""

    def extract_dates(self, block_text: str, idx: int) -> Tuple[Optional[BaseExtractedEntity], Optional[BaseExtractedEntity], bool, int]:
        match = re.search(YEAR_RANGE_REGEX, block_text, re.IGNORECASE)
        if not match:
            # Single year match fallback
            yr_match = re.search(r"\b(20\d{2}|19\d{2})\b", block_text)
            if yr_match:
                yr = yr_match.group(1)
                end_ent = BaseExtractedEntity(
                    entity_id=f"edu_end_date_{idx:03d}",
                    value=f"{yr}-05",
                    raw=yr,
                    normalized_value=f"{yr}-05",
                    metadata=ExtractionMetadata(confidence=0.90, source="regex", extractor="EducationDateExtractor"),
                )
                return None, end_ent, False, 12
            return None, None, False, 0

        y1, y2_raw = match.groups()
        start_norm = f"{y1}-08"
        is_current = "present" in y2_raw.lower() or "current" in y2_raw.lower()

        if is_current:
            end_norm = "Present"
            duration = (2026 - int(y1)) * 12
        else:
            y2_digit = re.search(r"\d{4}", y2_raw)
            y2_val = y2_digit.group(0) if y2_digit else y1
            end_norm = f"{y2_val}-05"
            duration = max(12, (int(y2_val) - int(y1)) * 12)

        start_ent = BaseExtractedEntity(
            entity_id=f"edu_start_date_{idx:03d}",
            value=start_norm,
            raw=y1,
            normalized_value=start_norm,
            metadata=ExtractionMetadata(confidence=0.95, source="regex", extractor="EducationDateExtractor"),
        )
        end_ent = BaseExtractedEntity(
            entity_id=f"edu_end_date_{idx:03d}",
            value=end_norm,
            raw=y2_raw,
            normalized_value=end_norm,
            metadata=ExtractionMetadata(confidence=0.95, source="regex", extractor="EducationDateExtractor"),
        )

        return start_ent, end_ent, is_current, duration

class GradeExtractor:
    """Extracts CGPA, GPA, percentage, and scale."""

    def extract_grade(self, block_text: str) -> Optional[GradeInfo]:
        # 1. CGPA match e.g. 8.7 CGPA, CGPA: 9.12/10
        cgpa_match = re.search(r"(?i)(?:cgpa|gpa)[:\s]*(\d{1,2}(?:\.\d{1,2})?)\s*(?:/\s*(\d{1,2}))?", block_text)
        if cgpa_match:
            val = cgpa_match.group(1)
            scale = cgpa_match.group(2) if cgpa_match.group(2) else "10.0"
            try:
                norm_pct = round((float(val) / float(scale)) * 100.0, 2)
            except Exception:
                norm_pct = None
            return GradeInfo(grade_value=val, grade_scale=scale, normalized_percentage=norm_pct)

        # 2. Percentage match e.g. 89% or 94.5%
        pct_match = re.search(r"(\d{1,3}(?:\.\d{1,2})?)\s*%", block_text)
        if pct_match:
            val = pct_match.group(1)
            return GradeInfo(grade_value=f"{val}%", grade_scale="100%", normalized_percentage=float(val))

        return None

class HonorExtractor:
    """Extracts academic honors, awards, and distinctions."""

    def __init__(self, honors: List[str]) -> None:
        self.honors = honors

    def extract_honors(self, block_text: str, idx: int) -> List[BaseExtractedEntity]:
        found = []
        lower_text = block_text.lower()
        count = 1
        for h in self.honors:
            if h.lower() in lower_text:
                meta = ExtractionMetadata(confidence=0.95, source="dictionary", extractor="HonorExtractor")
                found.append(BaseExtractedEntity(
                    entity_id=f"edu_honor_{idx:03d}_{count:02d}",
                    value=h.title(),
                    raw=h,
                    normalized_value=h.title(),
                    metadata=meta,
                ))
                count += 1
        return found
