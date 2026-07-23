"""
Contact Validator Component for Phase 5.1 Contact Intelligence Engine.
Generates non-blocking warnings for malformed or duplicate contact entries.
"""

import re
from typing import List, Dict, Any
from ..models.contact import ContactIntelligence
from ..utils.logger import setup_logger

logger = setup_logger("RPI.ContactValidator")

RFC_EMAIL_REGEX = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"

class ContactValidator:
    """Validates emails, phones, URLs, and checks for duplicates or missing name entries."""

    def validate_contact_info(self, contact: ContactIntelligence) -> Dict[str, Any]:
        """Runs non-blocking validation rules on ContactIntelligence model."""
        logger.info("ContactValidator verifying ContactIntelligence model")

        warnings: List[str] = []
        is_valid = True

        # 1. Full Name check
        if not contact.full_name or not contact.full_name.value.strip():
            warnings.append("Full Name missing or empty in contact info")

        # 2. Email Validation
        seen_emails = set()
        for e in contact.emails:
            if not re.match(RFC_EMAIL_REGEX, e.value):
                warnings.append(f"Invalid RFC email format: '{e.value}'")
                is_valid = False
            if e.value in seen_emails:
                warnings.append(f"Duplicate email detected: '{e.value}'")
            seen_emails.add(e.value)

        # 3. Phone Validation
        seen_phones = set()
        for p in contact.phones:
            digits = re.sub(r"\D", "", p.value)
            if len(digits) < 7 or len(digits) > 15:
                warnings.append(f"Invalid phone digit count ({len(digits)} digits): '{p.value}'")
            if p.value in seen_phones:
                warnings.append(f"Duplicate phone detected: '{p.value}'")
            seen_phones.add(p.value)

        # 4. URL Validation
        all_urls = []
        for field in ["linkedin", "github", "portfolio", "website"]:
            val = getattr(contact, field)
            if val:
                all_urls.append(val.value)
        for link in contact.other_links:
            all_urls.append(link.value)

        seen_urls = set()
        for u in all_urls:
            if u in seen_urls:
                warnings.append(f"Duplicate URL detected: '{u}'")
            seen_urls.add(u)

        result = {
            "is_valid": is_valid and len(warnings) == 0,
            "has_name": bool(contact.full_name and contact.full_name.value.strip()),
            "email_count": len(contact.emails),
            "phone_count": len(contact.phones),
            "warnings": warnings,
        }

        logger.info(f"Contact Validation Completed | Valid: {result['is_valid']} | Warnings: {len(warnings)}")
        return result
