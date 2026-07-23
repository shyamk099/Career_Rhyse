"""
Specialized Company Extractor.
"""

import re
from typing import List, Dict, Any, Optional
from ...models.extraction import BaseExtractedEntity, ExtractionMetadata

class CompanyExtractor:
    """Extracts company names using layout, capitalization, and company keywords."""

    def __init__(self, company_keywords: List[str]) -> None:
        self.company_keywords = [k.lower() for k in company_keywords]

    def extract_company(self, block_text: str, idx: int) -> Optional[BaseExtractedEntity]:
        lines = [l.strip() for l in block_text.splitlines() if l.strip()]

        for l_str in lines:
            lower_line = l_str.lower()
            if any(kw in lower_line for kw in self.company_keywords):
                meta = ExtractionMetadata(confidence=0.95, source="dictionary", extractor="CompanyExtractor", rule="CompanyKeywordMatch")
                return BaseExtractedEntity(entity_id=f"exp_company_{idx:03d}", value=l_str, raw=l_str, normalized_value=l_str, metadata=meta)

        # Heuristic fallback: First title-cased line that isn't a date or designation
        for l_str in lines[:2]:
            words = l_str.split()
            if 1 <= len(words) <= 4 and (l_str.istitle() or l_str.isupper()):
                meta = ExtractionMetadata(confidence=0.80, source="heuristic", extractor="CompanyExtractor", rule="TitleCaseHeaderHeuristic")
                return BaseExtractedEntity(entity_id=f"exp_company_{idx:03d}", value=l_str, raw=l_str, normalized_value=l_str, metadata=meta)

        return None
