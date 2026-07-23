"""
Modular ContactExtractor Orchestrator.
Delegates entity parsing to specialized NameExtractor, EmailExtractor, PhoneExtractor, LocationExtractor, and ProfileClassifier modules.
"""

import os
import json
from typing import List, Dict, Any, Optional
from ...models.layout import LayoutDocument, TextBlock
from ...models.section import ResumeSection
from ...models.contact import ContactIntelligence
from .name_extractor import NameExtractor
from .email_extractor import EmailExtractor
from .phone_extractor import PhoneExtractor
from .location_extractor import LocationExtractor
from .profile_classifier import ProfileClassifier
from ...utils.logger import setup_logger

logger = setup_logger("RPI.ContactExtractor")

RESOURCES_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "resources"))

class ContactExtractor:
    """Orchestrates Phase 5.1 Contact Entity Extraction."""

    def __init__(self) -> None:
        self.contact_patterns = self._load_json("contact_patterns.json")
        self.url_patterns = self._load_json("url_patterns.json")
        self.social_profiles = self._load_json("social_profiles.json")

        self.name_extractor = NameExtractor()
        self.email_extractor = EmailExtractor(self.contact_patterns)
        self.phone_extractor = PhoneExtractor(self.contact_patterns)
        self.location_extractor = LocationExtractor(self.contact_patterns)
        self.profile_classifier = ProfileClassifier(self.url_patterns, self.social_profiles)

    def _load_json(self, filename: str) -> Dict[str, Any]:
        try:
            path = os.path.join(RESOURCES_DIR, filename)
            if os.path.exists(path):
                with open(path, "r", encoding="utf-8") as f:
                    return json.load(f)
        except Exception as e:
            logger.warning(f"Failed to load resource {filename}: {str(e)}")
        return {}

    def extract(self, layout_doc: LayoutDocument, sections: List[ResumeSection]) -> ContactIntelligence:
        """Extracts ContactIntelligence object using single-pass section traversal."""
        logger.info(f"ContactExtractor processing contact sections for: {layout_doc.file_path}")

        target_sec_ids = [s.section_id for s in sections if s.section_type in ("CONTACT", "HEADER")]
        target_blocks: List[TextBlock] = []

        for page in layout_doc.pages:
            for b in page.blocks:
                if any(b.block_id in s.block_ids for s in sections if s.section_id in target_sec_ids):
                    target_blocks.append(b)

        if not target_blocks and layout_doc.pages:
            target_blocks = sorted(layout_doc.pages[0].blocks, key=lambda b: b.reading_order_index)[:5]

        raw_text_parts = [b.text for b in target_blocks]
        concatenated_text = "\n".join(raw_text_parts)

        contact = ContactIntelligence(raw_text=concatenated_text)

        # Delegate extraction
        contact.full_name = self.name_extractor.extract_name(target_blocks)
        contact.emails = self.email_extractor.extract_emails(concatenated_text)
        contact.phones = self.phone_extractor.extract_phones(concatenated_text)
        contact.location = self.location_extractor.extract_location(concatenated_text)

        classified_profiles, other_links = self.profile_classifier.extract_and_classify_urls(concatenated_text)
        contact.other_links = other_links

        for field_name, entity in classified_profiles.items():
            if hasattr(contact, field_name):
                setattr(contact, field_name, entity)

        # Confidence
        has_name = 0.35 if contact.full_name else 0.0
        has_email = 0.35 if contact.emails else 0.0
        has_phone = 0.20 if contact.phones else 0.0
        has_links = 0.10 if (contact.linkedin or contact.github or contact.other_links) else 0.0
        contact.confidence = round(min(1.0, has_name + has_email + has_phone + has_links), 2)

        return contact
