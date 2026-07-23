"""
Abstract Base Interfaces for RPI Analyzer components.
"""

from abc import ABC, abstractmethod
from typing import Any, Dict

class IAnalyzer(ABC):
    """Interface for analyzers (Layout, Timeline, Impact, Confidence, etc.)."""
    
    @abstractmethod
    def analyze(self, data: Any) -> Any:
        """Perform analysis on provided resume structure or text."""
        pass
