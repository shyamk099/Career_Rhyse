"""
Skill Normalizer Component for Phase 5.4.
"""

from typing import Tuple
from ..models.skills import SkillsIntelligence
from ..utils.logger import setup_logger

logger = setup_logger("RPI.SkillNormalizer")

class SkillNormalizer:
    """Standardizes skill names and trims whitespace."""

    def normalize(self, skills_intel: SkillsIntelligence) -> Tuple[SkillsIntelligence, int]:
        norm_changes = 0
        for entry in skills_intel.skills:
            if entry.skill_name:
                entry.normalized_skill = entry.skill_name.strip()
                norm_changes += 1
        return skills_intel, norm_changes
