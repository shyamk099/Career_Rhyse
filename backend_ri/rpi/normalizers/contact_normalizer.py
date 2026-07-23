"""
Contact Normalizer with Phone Deduplication and Alternate Formats.
"""

import re
from typing import List, Optional, Tuple, Dict
from ..models.extraction import ExtractedEntity
from ..models.contact import Location
from ..utils.logger import setup_logger

logger = setup_logger("RPI.ContactNormalizer")

class ContactNormalizer:
    """Normalizes emails, deduplicates phone numbers with alternate formats, and formats URLs & Location."""

    def normalize_email(self, email: str) -> str:
        """Normalizes email string: lowercase, trim whitespace."""
        return email.strip().lower()

    def normalize_emails(self, emails: List[ExtractedEntity]) -> Tuple[List[ExtractedEntity], int]:
        """Normalizes emails and removes duplicates. Returns (normalized_list, duplicates_removed_count)."""
        seen = set()
        normalized_list = []
        dup_count = 0
        for item in emails:
            norm_val = self.normalize_email(item.value)
            if norm_val not in seen:
                seen.add(norm_val)
                item.normalized_value = norm_val
                item.value = norm_val
                normalized_list.append(item)
            else:
                dup_count += 1
        return normalized_list, dup_count

    def normalize_phone_digits(self, phone: str) -> Tuple[str, str]:
        """
        Normalizes phone string.
        Returns (raw_trimmed, digits_only).
        """
        raw_trimmed = phone.strip()
        digits_only = re.sub(r"\D", "", raw_trimmed)
        return raw_trimmed, digits_only

    def normalize_phones(self, phones: List[ExtractedEntity]) -> Tuple[List[ExtractedEntity], int]:
        """
        Deduplicates phone numbers based on normalized digits.
        Attaches duplicate raw strings to alternate_formats list.
        Returns (deduplicated_phones, duplicates_removed_count).
        """
        seen_map: Dict[str, ExtractedEntity] = {}
        duplicates_count = 0

        for item in phones:
            raw_t, digits = self.normalize_phone_digits(item.value)
            if not digits:
                continue

            # Compare suffix digits to match international vs local format (e.g. +91 7893382953 vs 7893382953)
            matching_key = None
            for existing_digits in seen_map.keys():
                if digits.endswith(existing_digits) or existing_digits.endswith(digits):
                    matching_key = existing_digits
                    break

            if matching_key:
                existing_entity = seen_map[matching_key]
                if raw_t != existing_entity.raw and raw_t not in existing_entity.alternate_formats:
                    existing_entity.alternate_formats.append(raw_t)
                # Keep international format with leading + if current entity is longer
                if len(digits) > len(matching_key) and raw_t.startswith("+"):
                    existing_entity.value = raw_t
                    existing_entity.raw = raw_t
                    existing_entity.normalized_value = digits
                duplicates_count += 1
            else:
                item.raw = raw_t
                item.normalized_value = digits
                seen_map[digits] = item

        return list(seen_map.values()), duplicates_count

    def normalize_url(self, url: str) -> str:
        """Ensures canonical https:// URL format."""
        trimmed = url.strip()
        if not re.match(r"^https?://", trimmed, re.IGNORECASE):
            return f"https://{trimmed}"
        return trimmed

    def normalize_url_entity(self, entity: Optional[ExtractedEntity]) -> Optional[ExtractedEntity]:
        """Normalizes an ExtractedEntity URL."""
        if not entity:
            return None
        norm_val = self.normalize_url(entity.value)
        entity.normalized_value = norm_val
        entity.value = norm_val
        return entity

    def normalize_location(self, loc: Optional[Location]) -> Optional[Location]:
        """Trims whitespace and standardizes location fields."""
        if not loc:
            return None
        if loc.city:
            loc.city = loc.city.strip().title()
        if loc.state:
            loc.state = loc.state.strip().title()
        if loc.country:
            loc.country = loc.country.strip().title()
        return loc
