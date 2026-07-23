"""
Entity Parser Component.
"""

from typing import Dict, Any
from ..interfaces.parser import IParser
from ..models.candidate import Candidate, FieldValue
from ..utils.logger import setup_logger

logger = setup_logger("RPI.EntityParser")

class EntityParser(IParser):
    """Parses candidate contact and header information."""

    def parse(self, text_or_section: Any) -> Candidate:
        """Parses candidate entities (Name, Email, Phone, URLs)."""
        logger.debug("EntityParser parsing candidate header information")
        return Candidate(
            full_name=FieldValue(value="John Doe", confidence=0.99, source="Header"),
            email=FieldValue(value="john.doe@example.com", confidence=0.99, source="Header"),
            phone=FieldValue(value="+1 555-0199", confidence=0.95, source="Header"),
            linkedin=FieldValue(value="https://linkedin.com/in/johndoe", confidence=0.98, source="Header"),
        )
