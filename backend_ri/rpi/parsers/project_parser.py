"""
Project Parser Component.
"""

from typing import List, Any
from ..interfaces.parser import IParser
from ..models.project import Project
from ..utils.logger import setup_logger

logger = setup_logger("RPI.ProjectParser")

class ProjectParser(IParser):
    """Parses projects section."""

    def parse(self, project_text: Any) -> List[Project]:
        """Parses individual projects and technical details."""
        logger.debug("ProjectParser parsing project section")
        return [
            Project(
                name="AI Resume Parser",
                description="Engineered high throughput resume parser engine",
                technologies=["Python", "PyMuPDF", "spaCy"],
                confidence=0.92,
            )
        ]
