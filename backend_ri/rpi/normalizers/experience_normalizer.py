"""
Experience Normalizer Component for Phase 5.2.
"""

from typing import Tuple, List
from ..models.experience import ExperienceIntelligence
from ..utils.logger import setup_logger

logger = setup_logger("RPI.ExperienceNormalizer")

class ExperienceNormalizer:
    """Normalizes job titles, company names, and dates."""

    def normalize(self, exp_intel: ExperienceIntelligence) -> Tuple[ExperienceIntelligence, int]:
        norm_changes = 0
        for entry in exp_intel.experiences:
            if entry.company and entry.company.value:
                entry.company.normalized_value = entry.company.value.strip().title()
                norm_changes += 1
            if entry.designation and entry.designation.value:
                entry.designation.normalized_value = entry.designation.value.strip().title()
                norm_changes += 1
        return exp_intel, norm_changes
