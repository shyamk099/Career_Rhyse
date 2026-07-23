"""
Public Interface facade for RPI Engine.
"""

from typing import Union
from .pipeline import Pipeline
from .models.resume_document import ResumeDocument
from .utils.logger import setup_logger

logger = setup_logger("RPI.ResumeParser")

class ResumeParser:
    """
    Public Facade for Resume Parsing & Intelligence Engine.
    
    Usage:
        from rpi import ResumeParser
        parser = ResumeParser()
        resume_doc = parser.parse("../test_data/resume.pdf")
    """

    def __init__(self) -> None:
        self._pipeline = Pipeline()
        logger.info("ResumeParser initialized successfully")

    def parse(self, file_path: str) -> ResumeDocument:
        """
        Parses a resume file up to Phase 4 Section Detection and returns enriched master ResumeDocument.
        
        Args:
            file_path: Path to PDF, DOCX, or TXT resume file.
            
        Returns:
            ResumeDocument instance containing metadata, layout_document, and sections list.
        """
        logger.info(f"Starting resume parsing for file: {file_path}")
        return self._pipeline.run(file_path)
