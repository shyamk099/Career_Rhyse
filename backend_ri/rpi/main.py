"""
Public Main Module for RPI Engine.
Conforms strictly to Production Output Policy.
Does NOT generate duplicate <name>_extracted.json files in rpi/outputs/.
"""

import os
from typing import Dict, Any
from .parser import ResumeParser
from .models.resume_document import ResumeDocument

def parse_and_save(file_path: str) -> Dict[str, Any]:
    """
    Parses resume file up to Phase 4 Section Detection and updates master final_resume.json.
    
    Args:
        file_path: Path to resume document.
        
    Returns:
        Dictionary representation of master ResumeDocument.
    """
    parser = ResumeParser()
    resume_doc: ResumeDocument = parser.parse(file_path)
    return resume_doc.to_dict()

def process_upload(file_path: str) -> Dict[str, Any]:
    """Alias for parse_and_save."""
    return parse_and_save(file_path)
