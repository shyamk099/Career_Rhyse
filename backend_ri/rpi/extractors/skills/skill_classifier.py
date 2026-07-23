"""
Specialized Skill Classifier, Normalizer, Level Estimator, and Source Mapper Components for Phase 5.4.
"""

import re
from typing import List, Dict, Any, Tuple, Optional
from ...models.skills import SkillCandidate, SkillEntry
from ...models.extraction import ExtractionMetadata

class SkillNormalizer:
    """Normalizes skill names and maps aliases."""

    def __init__(self, alias_map: Dict[str, str]) -> None:
        self.alias_map = {k.lower(): v for k, v in alias_map.items()}

    def normalize_skill(self, raw_value: str) -> Tuple[str, str]:
        lower = raw_value.strip().lower()
        if lower in self.alias_map:
            return self.alias_map[lower], raw_value.strip()
        # Clean title casing
        clean = raw_value.strip()
        if len(clean) <= 4 and clean.isupper():
            return clean, clean
        return clean.title(), clean

class SkillClassifier:
    """Categorizes skills into technical domains and subcategories."""

    def __init__(self, categories: Dict[str, List[str]]) -> None:
        # Map lower skill name -> Category
        self.skill_category_map: Dict[str, str] = {}
        for cat_name, skill_list in categories.items():
            for s in skill_list:
                self.skill_category_map[s.lower()] = cat_name

    def classify(self, skill_name: str) -> str:
        lower = skill_name.lower()
        if lower in self.skill_category_map:
            return self.skill_category_map[lower]
        return "Tools"

class SkillLevelEstimator:
    """Estimates proficiency level (Beginner, Intermediate, Advanced, Expert)."""

    def estimate_level(self, mentioned_count: int, source_locations: List[str], total_exp_months: int) -> str:
        if mentioned_count >= 3 or ("Skills" in source_locations and total_exp_months >= 36):
            return "Expert"
        elif mentioned_count == 2 or ("Skills" in source_locations and total_exp_months >= 12):
            return "Advanced"
        elif "Skills" in source_locations:
            return "Intermediate"
        return "Intermediate"

class SkillSourceMapper:
    """Consolidates skill mentions across multiple source locations."""

    def map_sources(self, raw_mentions: List[Tuple[str, str]]) -> Tuple[List[str], int]:
        locs = list(dict.fromkeys([loc for loc, _ in raw_mentions]))
        return locs, len(raw_mentions)
