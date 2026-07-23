"""
Education Validator Component for Phase 5.3.
"""

from typing import Dict, Any, List
from ..models.education import EducationIntelligence
from ..utils.logger import setup_logger

logger = setup_logger("RPI.EducationValidator")

class EducationValidator:
    """Validates education entries and generates non-blocking warnings."""

    def validate(self, edu_intel: EducationIntelligence) -> Dict[str, Any]:
        warnings: List[str] = []
        for idx, entry in enumerate(edu_intel.education_entries, start=1):
            if not entry.institution:
                warnings.append(f"Education Entry #{idx} missing institution name")
            if not entry.degree:
                warnings.append(f"Education Entry #{idx} missing degree title")

        return {
            "is_valid": len(warnings) == 0,
            "education_count": len(edu_intel.education_entries),
            "warnings": warnings,
        }
