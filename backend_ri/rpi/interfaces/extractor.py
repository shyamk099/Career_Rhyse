"""
Abstract Base Interfaces for RPI Extractor components.
"""

from abc import ABC, abstractmethod
from ..models.document import TextDocument

class IExtractor(ABC):
    """Interface for document extractors (PDF, DOCX, TXT)."""
    
    @abstractmethod
    def extract(self, file_path: str) -> TextDocument:
        """Extract text and layout information from document file into TextDocument."""
        pass
