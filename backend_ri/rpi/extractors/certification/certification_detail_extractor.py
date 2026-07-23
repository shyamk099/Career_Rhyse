"""
Specialized Certification Name, Provider, Date, Credential ID, URL, Skill Mapper, and Category Classifier.
"""

import re
from typing import List, Dict, Any, Optional, Tuple
from ...models.extraction import BaseExtractedEntity, ExtractionMetadata
from ...models.skills import SkillsIntelligence
from ...models.certification import SkillReference

YEAR_RANGE_REGEX = r"\b(20\d{2}|19\d{2})\b"

class CertificationNameExtractor:
    """Extracts certification title."""

    def extract_name(self, block_text: str, idx: int) -> Optional[BaseExtractedEntity]:
        lines = [l.strip() for l in block_text.splitlines() if l.strip() and l.strip().upper() not in ("CERTIFICATIONS", "LICENSES", "CREDENTIALS")]
        if not lines:
            return None

        first_line = lines[0]
        clean = re.sub(r"^(?:certification[:\s-]*|credential[:\s-]*)", "", first_line, flags=re.IGNORECASE).strip()
        if not clean:
            clean = first_line

        meta = ExtractionMetadata(confidence=0.95, source="heading_heuristic", extractor="CertificationNameExtractor")
        return BaseExtractedEntity(
            entity_id=f"cert_name_{idx:03d}",
            value=clean,
            raw=first_line,
            normalized_value=clean.title(),
            metadata=meta,
        )

class CertificationProviderExtractor:
    """Extracts issuing organization (AWS, Microsoft, Databricks, Google, Coursera, etc.)."""

    def __init__(self, provider_map: Dict[str, List[str]]) -> None:
        self.provider_map = provider_map

    def extract_provider(self, block_text: str, idx: int) -> Optional[BaseExtractedEntity]:
        lower = block_text.lower()
        for canonical, aliases in self.provider_map.items():
            if any(re.search(r"\b" + re.escape(alias) + r"\b", lower) for alias in aliases):
                meta = ExtractionMetadata(confidence=0.95, source="dictionary", extractor="CertificationProviderExtractor")
                return BaseExtractedEntity(
                    entity_id=f"cert_provider_{idx:03d}",
                    value=canonical,
                    raw=canonical,
                    normalized_value=canonical,
                    metadata=meta,
                )
        return None

class CertificationDateExtractor:
    """Extracts issue date, expiry date, and never_expires status."""

    def extract_dates(self, block_text: str, idx: int) -> Tuple[Optional[BaseExtractedEntity], Optional[BaseExtractedEntity], bool]:
        dates = re.findall(YEAR_RANGE_REGEX, block_text)
        never_exp = "never expires" in block_text.lower() or "no expiration" in block_text.lower() or len(dates) <= 1

        issue_ent = BaseExtractedEntity(
            entity_id=f"cert_issue_date_{idx:03d}",
            value=f"{dates[0]}-01",
            raw=dates[0],
            normalized_value=f"{dates[0]}-01",
            metadata=ExtractionMetadata(confidence=0.90, source="regex", extractor="CertificationDateExtractor")
        ) if dates else None

        expiry_ent = BaseExtractedEntity(
            entity_id=f"cert_expiry_date_{idx:03d}",
            value=f"{dates[1]}-12",
            raw=dates[1],
            normalized_value=f"{dates[1]}-12",
            metadata=ExtractionMetadata(confidence=0.90, source="regex", extractor="CertificationDateExtractor")
        ) if len(dates) > 1 and not never_exp else None

        return issue_ent, expiry_ent, never_exp

class CertificationIdExtractor:
    """Extracts credential ID, license number, or verification code."""

    def extract_id(self, block_text: str, idx: int) -> Optional[BaseExtractedEntity]:
        match = re.search(r"(?i)\b(?:credential\s*id|license|certificate\s*id|id)[:\s]*([a-z0-9-]{5,30})\b", block_text)
        if match:
            val = match.group(1)
            meta = ExtractionMetadata(confidence=0.95, source="regex", extractor="CertificationIdExtractor")
            return BaseExtractedEntity(
                entity_id=f"cert_cred_id_{idx:03d}",
                value=val,
                raw=val,
                normalized_value=val,
                metadata=meta,
            )
        return None

class CertificationUrlExtractor:
    """Extracts credential verification URL."""

    def extract_url(self, block_text: str, idx: int) -> Optional[BaseExtractedEntity]:
        match = re.search(r"https?://[^\s]+", block_text, re.IGNORECASE)
        if match:
            val = match.group(0)
            meta = ExtractionMetadata(confidence=0.95, source="regex", extractor="CertificationUrlExtractor")
            return BaseExtractedEntity(
                entity_id=f"cert_url_{idx:03d}",
                value=val,
                raw=val,
                normalized_value=val,
                metadata=meta,
            )
        return None

class CertificationSkillMapper:
    """Links skills to canonical skill IDs from Skills Intelligence."""

    def map_skills(self, block_text: str, skills_intel: Optional[SkillsIntelligence] = None) -> List[SkillReference]:
        refs: List[SkillReference] = []
        if not skills_intel or not skills_intel.skills:
            return refs

        lower = block_text.lower()
        for s in skills_intel.skills:
            if re.search(r"\b" + re.escape(s.skill_name.lower()) + r"\b", lower):
                refs.append(SkillReference(skill_id=s.skill_id, skill_name=s.skill_name))
        return refs

class CertificationCategoryClassifier:
    """Classifies certification category (Cloud, Data Engineering, DevOps, Agile)."""

    def __init__(self, category_map: Dict[str, List[str]]) -> None:
        self.category_map = category_map

    def classify_category(self, block_text: str, idx: int) -> BaseExtractedEntity:
        lower = block_text.lower()
        for cat, kws in self.category_map.items():
            if any(re.search(r"\b" + re.escape(kw) + r"\b", lower) for kw in kws):
                meta = ExtractionMetadata(confidence=0.90, source="dictionary", extractor="CertificationCategoryClassifier")
                return BaseExtractedEntity(
                    entity_id=f"cert_cat_{idx:03d}",
                    value=cat,
                    raw=cat,
                    normalized_value=cat,
                    metadata=meta,
                )

        meta = ExtractionMetadata(confidence=0.75, source="rule_engine", extractor="CertificationCategoryClassifier")
        return BaseExtractedEntity(
            entity_id=f"cert_cat_{idx:03d}",
            value="Others",
            raw="Others",
            normalized_value="Others",
            metadata=meta,
        )
