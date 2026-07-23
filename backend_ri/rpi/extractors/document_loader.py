"""
Document Loader Component for routing and format detection.
"""

import os
from typing import Optional
from .pdf_extractor import PDFExtractor
from .docx_extractor import DocxExtractor
from .txt_extractor import TxtExtractor
from ..models.document import TextDocument
from ..exceptions import UnsupportedFileException, ValidationException, ExtractionException
from ..utils.file_detector import FileDetector
from ..utils.logger import setup_logger

logger = setup_logger("RPI.DocumentLoader")

class DocumentLoader:
    """Detects document type and orchestrates format-specific extraction."""

    def __init__(self) -> None:
        self.pdf_extractor = PDFExtractor()
        self.docx_extractor = DocxExtractor()
        self.txt_extractor = TxtExtractor()

    def load_document(self, file_path: str) -> TextDocument:
        """
        Validates file existence, detects file extension, and extracts TextDocument.
        """
        logger.info(f"Loading document: {file_path}")

        if not os.path.exists(file_path):
            raise ValidationException(f"File not found: {file_path}")

        file_size = os.path.getsize(file_path)
        if file_size == 0:
            raise ValidationException(f"File is empty (0 bytes): {file_path}")

        ext = FileDetector.get_extension(file_path)

        if ext == ".pdf":
            logger.info(f"Detected PDF document format for {file_path}")
            return self.pdf_extractor.extract(file_path)
        elif ext == ".docx":
            logger.info(f"Detected DOCX document format for {file_path}")
            return self.docx_extractor.extract(file_path)
        elif ext == ".txt":
            logger.info(f"Detected TXT document format for {file_path}")
            return self.txt_extractor.extract(file_path)
        else:
            logger.error(f"Unsupported file format '{ext}' for file {file_path}")
            raise UnsupportedFileException(f"Unsupported file extension: {ext}")
