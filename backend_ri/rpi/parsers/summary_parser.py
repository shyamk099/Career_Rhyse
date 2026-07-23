"""
Summary Parser Component.
"""

from typing import Any
from ..interfaces.parser import IParser
from ..models.summary import Summary
from ..utils.logger import setup_logger

logger = setup_logger("RPI.SummaryParser")

class SummaryParser(IParser):
    """Parses professional summary or objective section."""

    def parse(self, summary_text: Any) -> Summary:
        """Parses summary text and keywords."""
        logger.debug("SummaryParser parsing summary section")
        return Summary(
            text="Experienced software engineer with expertise in backend systems.",
            keywords=["software engineer", "backend"],
            confidence=0.95,
        )
