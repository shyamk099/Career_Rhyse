"""
Skill Validator Component for Phase 5.4.
"""

from typing import Dict, Any, List
from ..models.skills import SkillsIntelligence
from ..utils.logger import setup_logger

logger = setup_logger("RPI.SkillValidator")

class SkillValidator:
    """Validates skill entries and generates non-blocking warnings."""

    def validate(self, skills_intel: SkillsIntelligence) -> Dict[str, Any]:
        warnings: List[str] = []
        if not skills_intel.skills:
            warnings.append("No skills extracted from document")
        return {
            "is_valid": len(warnings) == 0,
            "skills_count": len(skills_intel.skills),
            "warnings": warnings,
        }
