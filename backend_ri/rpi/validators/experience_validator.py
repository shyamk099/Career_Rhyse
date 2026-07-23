"""
Experience Validator Component for Phase 5.2.
"""

from typing import Dict, Any, List
from ..models.experience import ExperienceIntelligence
from ..utils.logger import setup_logger

logger = setup_logger("RPI.ExperienceValidator")

class ExperienceValidator:
    """Validates experience entities and generates non-blocking warnings."""

    def validate(self, exp_intel: ExperienceIntelligence) -> Dict[str, Any]:
        warnings: List[str] = []
        for idx, entry in enumerate(exp_intel.experiences, start=1):
            if not entry.company:
                warnings.append(f"Experience Entry #{idx} missing company name")
            if not entry.designation:
                warnings.append(f"Experience Entry #{idx} missing job designation")
            if not entry.start_date:
                warnings.append(f"Experience Entry #{idx} missing start date")

        return {
            "is_valid": len(warnings) == 0,
            "experience_count": len(exp_intel.experiences),
            "warnings": warnings,
        }
