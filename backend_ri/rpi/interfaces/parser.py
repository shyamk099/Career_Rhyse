"""
Abstract Base Interfaces for RPI Parser components.
"""

from abc import ABC, abstractmethod
from typing import Any, Dict

class IParser(ABC):
    """Interface for sub-section parsers (Entity, Experience, Education, etc.)."""
    
    @abstractmethod
    def parse(self, raw_data: Any) -> Any:
        """Parse entity or section logic from input data."""
        pass
