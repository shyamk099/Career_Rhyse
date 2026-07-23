"""
Specialized Technology, Responsibility, and Achievement Extractors.
"""

import re
from typing import List, Tuple
from ...models.extraction import BaseExtractedEntity, ExtractionMetadata

ACHIEVEMENT_VERBS = {
    "reduced", "improved", "built", "designed", "optimized", "led",
    "migrated", "architected", "increased", "decreased", "automated", "created"
}

class ExperienceDetailExtractor:
    """Extracts technologies used and separates responsibilities from achievements."""

    def __init__(self, tech_dictionary: List[str]) -> None:
        self.tech_dictionary = tech_dictionary

    def extract_technologies(self, block_text: str, idx: int) -> List[BaseExtractedEntity]:
        techs = []
        lower_text = block_text.lower()
        count = 1
        for tech in self.tech_dictionary:
            pat = r"\b" + re.escape(tech.lower()) + r"\b"
            if re.search(pat, lower_text):
                meta = ExtractionMetadata(confidence=0.95, source="dictionary", extractor="TechnologyExtractor")
                techs.append(BaseExtractedEntity(
                    entity_id=f"exp_tech_{idx:03d}_{count:02d}",
                    value=tech.title(),
                    raw=tech,
                    normalized_value=tech.title(),
                    metadata=meta,
                ))
                count += 1
        return techs

    def extract_bullets(self, block_text: str) -> Tuple[List[str], List[str]]:
        responsibilities = []
        achievements = []

        lines = [l.strip() for l in block_text.splitlines() if l.strip()]
        for l_str in lines:
            clean_line = re.sub(r"^[\bullet\*\-\d\.]+\s*", "", l_str).strip()
            if not clean_line:
                continue

            words = clean_line.split()
            first_word = words[0].lower() if words else ""

            if first_word in ACHIEVEMENT_VERBS or any(c.isdigit() and "%" in clean_line for c in clean_line):
                achievements.append(clean_line)
            else:
                responsibilities.append(clean_line)

        return responsibilities, achievements
