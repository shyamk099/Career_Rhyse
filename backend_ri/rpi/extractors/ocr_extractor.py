"""
OCR Extractor Component (Future Extension).
"""

from typing import Dict, Any
from ..interfaces.extractor import IExtractor
from ..utils.logger import setup_logger

logger = setup_logger("RPI.OCRExtractor")

class OCRExtractor(IExtractor):
    """OCR Image Resume extractor module."""

    def extract(self, file_path: str) -> Dict[str, Any]:
        """Extract text from scanned image/PDF using OCR."""
        logger.debug(f"OCRExtractor called for {file_path}")
        return {
            "raw_text": "[Placeholder OCR Raw Text]",
            "confidence": 0.0,
        }
