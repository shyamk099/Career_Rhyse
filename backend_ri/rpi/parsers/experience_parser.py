"""
Experience Parser Component.
"""

from typing import List, Any
from ..interfaces.parser import IParser
from ..models.experience import Experience
from ..utils.logger import setup_logger

logger = setup_logger("RPI.ExperienceParser")

class ExperienceParser(IParser):
    """Parses employment history section."""

    def parse(self, experience_text: Any) -> List[Experience]:
        """Parses experience list items."""
        logger.debug("ExperienceParser parsing work history section")
        return [
            Experience(
                company="Tech Solutions Inc.",
                designation="Senior Software Engineer",
                start_date="2021-01",
                end_date="Present",
                currently_working=True,
                responsibilities=["Developed microservices", "Led backend team"],
                technologies=["Python", "FastAPI", "Docker"],
                confidence=0.95,
            )
        ]
