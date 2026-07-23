"""
Specialized Phone Extractor.
"""

import re
from typing import List, Dict, Any
from ...models.extraction import BaseExtractedEntity, ExtractedEntity, ExtractionMetadata

class PhoneExtractor:
    """Extracts phone numbers including international country codes."""

    def __init__(self, contact_patterns: Dict[str, Any]) -> None:
        self.patterns = contact_patterns.get("phone", [])
        if isinstance(self.patterns, str):
            self.patterns = [self.patterns]

    def extract_phones(self, text: str) -> List[ExtractedEntity]:
        phones = []
        counter = 1
        for pat in self.patterns:
            matches = re.findall(pat, text)
            for m in matches:
                digits = re.sub(r"\D", "", m)
                if 7 <= len(digits) <= 15:
                    meta = ExtractionMetadata(confidence=0.95, source="regex", extractor="PhoneExtractor", rule="InternationalFormat")
                    phones.append(BaseExtractedEntity(
                        entity_id=f"contact_phone_{counter:03d}",
                        value=m.strip(),
                        raw=m.strip(),
                        normalized_value=digits,
                        metadata=meta
                    ))
                    counter += 1
        return phones
