"""
Award Normalizer and Validator Components.
"""

from typing import Tuple, Dict, Any, List
from ...models.awards import AwardsIntelligence
from ...utils.logger import setup_logger

logger = setup_logger("RPI.AwardNormalizer")

class AwardNormalizer:
    """Normalizes award titles."""

    def normalize(self, awards_intel: AwardsIntelligence) -> Tuple[AwardsIntelligence, int]:
        norm_changes = 0
        for entry in awards_intel.awards:
            if entry.award_name and entry.award_name.value:
                entry.award_name.normalized_value = entry.award_name.value.strip().title()
                norm_changes += 1
        return awards_intel, norm_changes

class AwardValidator:
    """Validates award entries and generates non-blocking warnings."""

    def validate(self, awards_intel: AwardsIntelligence) -> Dict[str, Any]:
        warnings: List[str] = []
        for idx, entry in enumerate(awards_intel.awards, start=1):
            if not entry.award_name:
                warnings.append(f"Award Entry #{idx} missing title")

        return {
            "is_valid": len(warnings) == 0,
            "award_count": len(awards_intel.awards),
            "warnings": warnings,
        }
