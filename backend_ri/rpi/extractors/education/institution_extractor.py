"""
Specialized Institution & Degree Extractor Components for Phase 5.3.
"""

import re
from typing import List, Dict, Any, Optional
from ...models.extraction import BaseExtractedEntity, ExtractionMetadata

class InstitutionExtractor:
    """Extracts academic institution names using keyword patterns and dictionaries."""

    def __init__(self, keywords: List[str]) -> None:
        self.keywords = [k.lower() for k in keywords]

    def extract_institution(self, block_text: str, idx: int) -> Optional[BaseExtractedEntity]:
        lines = [l.strip() for l in block_text.splitlines() if l.strip()]

        for l_str in lines:
            lower = l_str.lower()
            if any(kw in lower for kw in self.keywords):
                meta = ExtractionMetadata(confidence=0.95, source="dictionary", extractor="InstitutionExtractor", rule="KeywordMatch")
                return BaseExtractedEntity(entity_id=f"edu_institution_{idx:03d}", value=l_str, raw=l_str, normalized_value=l_str, metadata=meta)

        # Heuristic fallback: Title case line containing 'of' or 'in' or uppercase abbreviation
        for l_str in lines:
            if len(l_str.split()) <= 6 and (l_str.istitle() or l_str.isupper()):
                meta = ExtractionMetadata(confidence=0.75, source="heuristic", extractor="InstitutionExtractor", rule="TitleCaseHeuristic")
                return BaseExtractedEntity(entity_id=f"edu_institution_{idx:03d}", value=l_str, raw=l_str, normalized_value=l_str, metadata=meta)

        return None

class DegreeExtractor:
    """Extracts degree names matching degree_dictionary.json."""

    def __init__(self, degree_aliases: Dict[str, str]) -> None:
        self.degree_aliases = degree_aliases

    def extract_degree(self, block_text: str, idx: int) -> Optional[BaseExtractedEntity]:
        lower_text = block_text.lower()

        # Sort aliases by length descending so longer matches take precedence
        sorted_keys = sorted(self.degree_aliases.keys(), key=len, reverse=True)

        for alias in sorted_keys:
            pat = r"\b" + re.escape(alias) + r"\b"
            if re.search(pat, lower_text):
                canonical = self.degree_aliases[alias]
                meta = ExtractionMetadata(confidence=0.95, source="dictionary", extractor="DegreeExtractor", rule="AliasMatch")
                return BaseExtractedEntity(
                    entity_id=f"edu_degree_{idx:03d}",
                    value=canonical,
                    raw=alias,
                    normalized_value=canonical,
                    metadata=meta,
                )

        return None
