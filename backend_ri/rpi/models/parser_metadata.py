"""
Parser Diagnostic Metadata Model.
"""

from dataclasses import dataclass, field
from typing import List, Optional

@dataclass
class ParserMetadata:
    processing_time_ms: float = 0.0
    extractor: Optional[str] = None
    layout_engine: Optional[str] = None
    section_engine: Optional[str] = None
    parser_version: str = "1.0.0"
    warnings: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    fallback_used: bool = False
    ocr_used: bool = False
