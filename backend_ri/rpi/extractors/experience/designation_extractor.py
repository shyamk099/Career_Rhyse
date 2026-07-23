"""
Specialized Designation Extractor.
"""

from typing import List, Optional
from ...models.extraction import BaseExtractedEntity, ExtractionMetadata

class DesignationExtractor:
    """Extracts job designations matching designations.json dictionary."""

    def __init__(self, designations: List[str]) -> None:
        self.designations = [d.lower() for d in designations]

    def extract_designation(self, block_text: str, idx: int) -> Optional[BaseExtractedEntity]:
        lines = [l.strip() for l in block_text.splitlines() if l.strip()]

        for l_str in lines:
            lower_line = l_str.lower()
            for des in self.designations:
                if des in lower_line:
                    meta = ExtractionMetadata(confidence=0.95, source="dictionary", extractor="DesignationExtractor", rule="DesignationDictionaryMatch")
                    return BaseExtractedEntity(entity_id=f"exp_designation_{idx:03d}", value=l_str.title(), raw=l_str, normalized_value=des.title(), metadata=meta)

        return None
