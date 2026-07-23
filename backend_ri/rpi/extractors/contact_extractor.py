"""
Contact Extractor Component for Phase 5.1 Contact Intelligence Engine.
Executes single-pass extraction over CONTACT / HEADER section blocks.
"""

import os
import json
import re
from typing import List, Dict, Any, Optional
from ..models.layout import LayoutDocument, TextBlock
from ..models.section import ResumeSection
from ..models.contact import ContactInfo, EntityValue, Location
from ..utils.logger import setup_logger

logger = setup_logger("RPI.ContactExtractor")

RESOURCES_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "resources"))

class ContactExtractor:
    """Extracts Name, Emails, Phones, Location, and Social/Coding URLs from Phase 4 CONTACT / HEADER sections."""

    def __init__(self) -> None:
        self.contact_patterns = self._load_json("contact_patterns.json")
        self.url_patterns = self._load_json("url_patterns.json")
        self.social_profiles = self._load_json("social_profiles.json")
        self.country_codes = self._load_json("country_codes.json")

    def _load_json(self, filename: str) -> Dict[str, Any]:
        try:
            path = os.path.join(RESOURCES_DIR, filename)
            if os.path.exists(path):
                with open(path, "r", encoding="utf-8") as f:
                    return json.load(f)
        except Exception as e:
            logger.warning(f"Failed to load resource {filename}: {str(e)}")
        return {}

    def extract(self, layout_doc: LayoutDocument, sections: List[ResumeSection]) -> ContactInfo:
        """Extracts ContactInfo model by analyzing CONTACT and HEADER section blocks."""
        logger.info(f"ContactExtractor processing contact sections for: {layout_doc.file_path}")

        # Filter blocks belonging to CONTACT or HEADER sections
        target_sec_ids = [s.section_id for s in sections if s.section_type in ("CONTACT", "HEADER")]
        target_blocks: List[TextBlock] = []

        for page in layout_doc.pages:
            for b in page.blocks:
                if any(b.block_id in s.block_ids for s in sections if s.section_id in target_sec_ids):
                    target_blocks.append(b)

        # Fallback to page 1 top blocks if no explicit contact section
        if not target_blocks and layout_doc.pages:
            target_blocks = sorted(layout_doc.pages[0].blocks, key=lambda b: b.reading_order_index)[:5]

        raw_text_parts = [b.text for b in target_blocks]
        concatenated_text = "\n".join(raw_text_parts)

        contact = ContactInfo(raw_text=concatenated_text)

        # 1. Extract Full Name (From top candidate text block)
        name_entity = self._extract_full_name(target_blocks)
        contact.full_name = name_entity

        # 2. Extract Emails
        contact.emails = self._extract_emails(concatenated_text)

        # 3. Extract Phones
        contact.phones = self._extract_phones(concatenated_text)

        # 4. Extract Location
        contact.location = self._extract_location(concatenated_text)

        # 5. Extract URLs & Social/Coding Profiles
        self._extract_urls_and_profiles(concatenated_text, contact)

        # Overall section confidence score
        has_name = 0.35 if contact.full_name else 0.0
        has_email = 0.35 if contact.emails else 0.0
        has_phone = 0.20 if contact.phones else 0.0
        has_links = 0.10 if (contact.linkedin or contact.github or contact.other_links) else 0.0
        contact.confidence = round(min(1.0, has_name + has_email + has_phone + has_links), 2)

        return contact

    def _extract_full_name(self, blocks: List[TextBlock]) -> Optional[EntityValue]:
        for b in blocks:
            text_clean = b.text.strip()
            lines = [l.strip() for l in text_clean.splitlines() if l.strip()]
            for l_str in lines:
                # Ignore lines containing email, phone, or URL
                if "@" in l_str or "http" in l_str or "www." in l_str or any(c.isdigit() for c in l_str if c in "0123456789"):
                    continue

                words = l_str.split()
                # Name heuristic: 2-4 words, alphabetic or capitalized
                if 1 <= len(words) <= 4 and all(re.match(r"^[a-zA-Z\.\'-]+$", w) for w in words):
                    lower = l_str.lower()
                    if lower in ("resume", "curriculum vitae", "cv", "contact", "contact information"):
                        continue
                    return EntityValue(value=l_str, confidence=0.95, source="heuristic")
        return None

    def _extract_emails(self, text: str) -> List[EntityValue]:
        email_pattern = self.contact_patterns.get("email", r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
        matches = re.findall(email_pattern, text)
        emails = []
        for m in matches:
            emails.append(EntityValue(value=m, confidence=0.99, source="regex"))
        return emails

    def _extract_phones(self, text: str) -> List[EntityValue]:
        phones = []
        patterns = self.contact_patterns.get("phone", [])
        if isinstance(patterns, str):
            patterns = [patterns]

        for pat in patterns:
            matches = re.findall(pat, text)
            for m in matches:
                # Filter out short digit sequences
                digits = re.sub(r"\D", "", m)
                if 7 <= len(digits) <= 15:
                    phones.append(EntityValue(value=m, confidence=0.95, source="regex", raw=m))
        return phones

    def _extract_location(self, text: str) -> Optional[Location]:
        keywords = self.contact_patterns.get("location_keywords", [])
        lines = [l.strip() for l in text.splitlines() if l.strip()]

        raw_loc = ""
        is_remote = "remote" in text.lower() or "hybrid" in text.lower()

        for l_str in lines:
            if any(kw.lower() in l_str.lower() for kw in keywords):
                raw_loc = l_str
                break

        if not raw_loc and not is_remote:
            return None

        city = None
        state = None
        country = None

        if raw_loc:
            parts = [p.strip() for p in raw_loc.split(",") if p.strip()]
            if len(parts) >= 1:
                city = parts[0]
            if len(parts) >= 2:
                state = parts[1]
            if len(parts) >= 3:
                country = parts[2]

        return Location(
            city=city,
            state=state,
            country=country,
            raw_text=raw_loc,
            is_remote=is_remote,
        )

    def _extract_urls_and_profiles(self, text: str, contact: ContactInfo) -> None:
        url_pattern = self.url_patterns.get("generic_url", r"https?://[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}(?:/[^\s]*)?")
        raw_urls = re.findall(url_pattern, text)

        # Also search for domain links without https:// (e.g. linkedin.com/in/john)
        domain_patterns = [
            r"linkedin\.com/(?:in|pub|company)/[a-zA-Z0-9_-]+",
            r"github\.com/[a-zA-Z0-9_-]+",
            r"leetcode\.com/(?:u/)?([a-zA-Z0-9_-]+)",
            r"hackerrank\.com/([a-zA-Z0-9_-]+)",
        ]
        for dp in domain_patterns:
            matches = re.findall(dp, text)
            for m in matches:
                url_str = m if m.startswith("http") else f"https://{m}"
                if url_str not in raw_urls:
                    raw_urls.append(url_str)

        for url in raw_urls:
            url_clean = url.rstrip(".,)")
            entity = EntityValue(value=url_clean, confidence=0.95, source="url_pattern")

            # Match against profile patterns
            if "linkedin.com" in url_clean.lower():
                contact.linkedin = entity
            elif "github.com" in url_clean.lower():
                contact.github = entity
            elif any(p in url_clean.lower() for p in self.url_patterns.get("portfolio_domains", [])):
                contact.portfolio = entity
            elif "leetcode.com" in url_clean.lower():
                contact.leetcode = entity
            elif "hackerrank.com" in url_clean.lower():
                contact.hackerrank = entity
            elif "codechef.com" in url_clean.lower():
                contact.codechef = entity
            elif "codeforces.com" in url_clean.lower():
                contact.codeforces = entity
            elif "geeksforgeeks.org" in url_clean.lower():
                contact.geeksforgeeks = entity
            elif "kaggle.com" in url_clean.lower():
                contact.kaggle = entity
            elif "stackoverflow.com" in url_clean.lower():
                contact.stackoverflow = entity
            elif "medium.com" in url_clean.lower():
                contact.medium = entity
            elif "dev.to" in url_clean.lower():
                contact.devto = entity
            elif "behance.net" in url_clean.lower():
                contact.behance = entity
            elif "dribbble.com" in url_clean.lower():
                contact.dribbble = entity
            elif "twitter.com" in url_clean.lower() or "x.com" in url_clean.lower():
                contact.twitter = entity
            elif "youtube.com" in url_clean.lower():
                contact.youtube = entity
            else:
                contact.other_links.append(entity)
