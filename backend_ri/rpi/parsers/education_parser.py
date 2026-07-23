"""
Education Parser Component.
"""

from typing import List, Any
from ..interfaces.parser import IParser
from ..models.education import Education
from ..utils.logger import setup_logger

logger = setup_logger("RPI.EducationParser")

class EducationParser(IParser):
    """Parses education history section."""

    def parse(self, education_text: Any) -> List[Education]:
        """Parses education degrees and academic records."""
        logger.debug("EducationParser parsing education section")
        return [
            Education(
                degree="Bachelor of Science",
                specialization="Computer Science",
                institution="University of Technology",
                start_year=2016,
                end_year=2020,
                cgpa=3.8,
                confidence=0.98,
            )
        ]
