"""
Abstract Base Interfaces for RPI Builder components.
"""

from abc import ABC, abstractmethod
from typing import Any, Dict

class IBuilder(ABC):
    """Interface for Resume Builder and JSON Normalizer components."""
    
    @abstractmethod
    def build(self, parsed_components: Dict[str, Any]) -> Dict[str, Any]:
        """Assemble parsed components into canonical Resume JSON object."""
        pass
