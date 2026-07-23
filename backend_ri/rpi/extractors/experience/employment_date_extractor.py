"""
Specialized Employment Date Extractor & Duration Calculator.
Extracts start_date, end_date (YYYY-MM format), evaluates is_current flag, and calculates duration.
"""

import re
from datetime import datetime
from typing import Tuple, Optional, Dict, Any
from ...models.extraction import BaseExtractedEntity, ExtractionMetadata

MONTH_MAP = {
    "jan": "01", "january": "01", "feb": "02", "february": "02",
    "mar": "03", "march": "03", "apr": "04", "april": "04",
    "may": "05", "jun": "06", "june": "06", "jul": "07", "july": "07",
    "aug": "08", "august": "08", "sep": "09", "september": "09",
    "oct": "10", "october": "10", "nov": "11", "november": "11",
    "dec": "12", "december": "12"
}

DATE_RANGE_REGEX = r"(?i)\b(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?|\d{1,2})[\s/-]+(\d{4})\s*(?:to|-|–|—|\s)\s*(present|current|till date|\d{1,2}[\s/-]+\d{4}|[a-z]+[\s/-]+\d{4})\b"

class EmploymentDateExtractor:
    """Extracts employment date ranges and calculates duration in months and formatted text."""

    def extract_dates_and_duration(self, block_text: str, idx: int) -> Tuple[Optional[BaseExtractedEntity], Optional[BaseExtractedEntity], bool, int, str]:
        match = re.search(DATE_RANGE_REGEX, block_text)
        if not match:
            return None, None, False, 0, ""

        m1, y1, end_raw = match.groups()

        start_norm = self._normalize_month_year(m1, y1)
        is_current = end_raw.lower() in ("present", "current", "till date")

        if is_current:
            end_norm = "Present"
            now = datetime.now()
            end_year, end_month = now.year, now.month
        else:
            end_norm = end_raw.strip()
            end_parts = re.split(r"[\s/-]+", end_norm)
            if len(end_parts) >= 2:
                end_norm = self._normalize_month_year(end_parts[0], end_parts[1])

            try:
                parts = end_norm.split("-")
                end_year, end_month = int(parts[0]), int(parts[1])
            except Exception:
                end_year, end_month = datetime.now().year, datetime.now().month

        try:
            start_parts = start_norm.split("-")
            start_year, start_month = int(start_parts[0]), int(start_parts[1])
            months = max(1, (end_year - start_year) * 12 + (end_month - start_month + 1))
        except Exception:
            months = 12

        yrs = months // 12
        rem_mos = months % 12
        dur_text = f"{yrs} yrs {rem_mos} mos" if yrs > 0 else f"{rem_mos} mos"

        start_ent = BaseExtractedEntity(
            entity_id=f"exp_start_date_{idx:03d}",
            value=start_norm,
            raw=f"{m1} {y1}",
            normalized_value=start_norm,
            metadata=ExtractionMetadata(confidence=0.95, source="regex", extractor="EmploymentDateExtractor", rule="YYYY-MM Normalization"),
        )

        end_ent = BaseExtractedEntity(
            entity_id=f"exp_end_date_{idx:03d}",
            value=end_norm,
            raw=end_raw,
            normalized_value=end_norm,
            metadata=ExtractionMetadata(confidence=0.95, source="regex", extractor="EmploymentDateExtractor", rule="YYYY-MM Normalization"),
        )

        return start_ent, end_ent, is_current, months, dur_text

    def _normalize_month_year(self, month_str: str, year_str: str) -> str:
        m_clean = month_str.lower().strip()
        month_num = MONTH_MAP.get(m_clean, "01")
        if month_str.isdigit():
            month_num = f"{int(month_str):02d}"
        return f"{year_str}-{month_num}"
