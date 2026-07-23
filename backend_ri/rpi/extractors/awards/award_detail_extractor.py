"""
Specialized Award Extractors (Title, Provider, Date, Category Classifier).
"""

import re
from typing import List, Dict, Any, Optional
from ...models.extraction import BaseExtractedEntity, ExtractionMetadata

YEAR_REGEX = r"\b(20\d{2}|19\d{2})\b"

class AwardTitleExtractor:
    """Extracts award title."""

    def extract_title(self, block_text: str, idx: int) -> Optional[BaseExtractedEntity]:
        lines = [l.strip() for l in block_text.splitlines() if l.strip() and l.strip().upper() not in ("AWARDS", "HONORS", "ACHIEVEMENTS", "RECOGNITIONS")]
        if not lines:
            return None

        first_line = lines[0]
        clean = re.sub(r"^(?:award[:\s-]*|achievement[:\s-]*)", "", first_line, flags=re.IGNORECASE).strip()
        if not clean:
            clean = first_line

        meta = ExtractionMetadata(confidence=0.95, source="heading_heuristic", extractor="AwardTitleExtractor")
        return BaseExtractedEntity(
            entity_id=f"award_name_{idx:03d}",
            value=clean,
            raw=first_line,
            normalized_value=clean.title(),
            metadata=meta,
        )

class AwardProviderExtractor:
    """Extracts issuing organization for awards."""

    def extract_provider(self, block_text: str, idx: int) -> Optional[BaseExtractedEntity]:
        match = re.search(r"(?i)\b(?:by|from|issued by|organization)[:\s]*([A-Z][A-Za-z0-9\s&,-]{2,30})", block_text)
        if match:
            val = match.group(1).strip()
            meta = ExtractionMetadata(confidence=0.85, source="regex", extractor="AwardProviderExtractor")
            return BaseExtractedEntity(
                entity_id=f"award_provider_{idx:03d}",
                value=val,
                raw=val,
                normalized_value=val,
                metadata=meta,
            )
        return None

class AwardDateExtractor:
    """Extracts date of award."""

    def extract_date(self, block_text: str, idx: int) -> Optional[BaseExtractedEntity]:
        match = re.search(YEAR_REGEX, block_text)
        if match:
            val = f"{match.group(1)}-01"
            meta = ExtractionMetadata(confidence=0.90, source="regex", extractor="AwardDateExtractor")
            return BaseExtractedEntity(
                entity_id=f"award_date_{idx:03d}",
                value=val,
                raw=match.group(1),
                normalized_value=val,
                metadata=meta,
            )
        return None

class AwardCategoryClassifier:
    """Classifies award category (Academic, Professional, Competition, Research, Open Source)."""

    def __init__(self, category_map: Dict[str, List[str]]) -> None:
        self.category_map = category_map

    def classify_category(self, block_text: str, idx: int) -> BaseExtractedEntity:
        lower = block_text.lower()
        for cat, kws in self.category_map.items():
            if any(re.search(r"\b" + re.escape(kw) + r"\b", lower) for kw in kws):
                meta = ExtractionMetadata(confidence=0.90, source="dictionary", extractor="AwardCategoryClassifier")
                return BaseExtractedEntity(
                    entity_id=f"award_cat_{idx:03d}",
                    value=cat,
                    raw=cat,
                    normalized_value=cat,
                    metadata=meta,
                )

        meta = ExtractionMetadata(confidence=0.75, source="rule_engine", extractor="AwardCategoryClassifier")
        return BaseExtractedEntity(
            entity_id=f"award_cat_{idx:03d}",
            value="Professional",
            raw="Professional",
            normalized_value="Professional",
            metadata=meta,
        )
