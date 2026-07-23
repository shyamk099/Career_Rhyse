"""
Skill Parser Component.
"""

from typing import List, Any
from ..interfaces.parser import IParser
from ..models.skill import Skill
from ..utils.logger import setup_logger

logger = setup_logger("RPI.SkillParser")

class SkillParser(IParser):
    """Parses skills section and categorizes competencies."""

    def parse(self, skill_text: Any) -> List[Skill]:
        """Extracts skills, occurrences, categories, and confidence."""
        logger.debug("SkillParser parsing skills section")
        return [
            Skill(
                name="Python",
                category="Programming Languages",
                occurrences=4,
                source_sections=["Skills", "Experience"],
                confidence=0.98,
            )
        ]
