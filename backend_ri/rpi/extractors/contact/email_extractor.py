"""
Updated Contact Extractors with Deterministic Entity IDs.
"""

import re
from typing import List, Dict, Any
from ...models.extraction import BaseExtractedEntity, ExtractionMetadata

class EmailExtractor:
    """Extracts email addresses with deterministic entity IDs."""

    def __init__(self, contact_patterns: Dict[str, Any]) -> None:
        self.pattern = contact_patterns.get("email", r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")

    def extract_emails(self, text: str) -> List[BaseExtractedEntity]:
        matches = re.findall(self.pattern, text)
        emails = []
        for idx, m in enumerate(matches, start=1):
            norm_val = m.strip().lower()
            meta = ExtractionMetadata(confidence=0.99, source="regex", extractor="EmailExtractor", rule="RFC5322", normalized=True, validated=True)
            emails.append(BaseExtractedEntity(
                entity_id=f"contact_email_{idx:03d}",
                value=norm_val,
                raw=m,
                normalized_value=norm_val,
                metadata=meta,
            ))
        return emails

class PhoneExtractor:
    """Extracts phone numbers with deterministic entity IDs."""

    def __init__(self, contact_patterns: Dict[str, Any]) -> None:
        self.patterns = contact_patterns.get("phone", [])
        if isinstance(self.patterns, str):
            self.patterns = [self.patterns]

    def extract_phones(self, text: str) -> List[BaseExtractedEntity]:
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
                        metadata=meta,
                    ))
                    counter += 1
        return phones
