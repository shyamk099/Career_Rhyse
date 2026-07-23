"""
Project Validator Component for Phase 5.5.
"""

from typing import Dict, Any, List
from ..models.project import ProjectIntelligence
from ..utils.logger import setup_logger

logger = setup_logger("RPI.ProjectValidator")

class ProjectValidator:
    """Validates project entries and generates non-blocking warnings."""

    def validate(self, proj_intel: ProjectIntelligence) -> Dict[str, Any]:
        warnings: List[str] = []
        for idx, entry in enumerate(proj_intel.projects, start=1):
            if not entry.project_name:
                warnings.append(f"Project Entry #{idx} missing title")
            if not entry.technologies:
                warnings.append(f"Project Entry #{idx} missing technology stack")

        return {
            "is_valid": len(warnings) == 0,
            "project_count": len(proj_intel.projects),
            "warnings": warnings,
        }
