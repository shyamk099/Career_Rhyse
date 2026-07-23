"""
Project Normalizer Component for Phase 5.5.
"""

from typing import Tuple
from ..models.project import ProjectIntelligence
from ..utils.logger import setup_logger

logger = setup_logger("RPI.ProjectNormalizer")

class ProjectNormalizer:
    """Normalizes project names and technology entities."""

    def normalize(self, proj_intel: ProjectIntelligence) -> Tuple[ProjectIntelligence, int]:
        norm_changes = 0
        for entry in proj_intel.projects:
            if entry.project_name and entry.project_name.value:
                entry.normalized_name = entry.project_name.value.strip().title()
                norm_changes += 1
        return proj_intel, norm_changes
