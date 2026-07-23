"""
JSON Builder Component.
"""

from typing import Dict, Any
from ..models.resume import Resume
from ..utils.logger import setup_logger

logger = setup_logger("RPI.JSONBuilder")

class JSONBuilder:
    """Serializes Resume dataclass to canonical dictionary."""

    def build_json(self, resume_model: Resume) -> Dict[str, Any]:
        """Converts Resume object to canonical dictionary."""
        logger.debug("JSONBuilder building canonical dictionary")
        return resume_model.to_dict()
