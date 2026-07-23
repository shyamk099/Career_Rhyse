"""
Resume Metadata Model.
"""

from dataclasses import dataclass
from typing import Optional

@dataclass
class ResumeMetadata:
    schema_version: str = "1.0.0"
    parser_version: str = "1.0.0"
    generated_at: Optional[str] = None
    input_file_name: Optional[str] = None
    input_file_type: Optional[str] = None
    input_file_size: int = 0
    pages: int = 1
    language: str = "en"
    encoding: str = "utf-8"
    checksum: Optional[str] = None
