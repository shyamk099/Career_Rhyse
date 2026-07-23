"""
ATS Metadata Model.
"""

from dataclasses import dataclass, field
from typing import List, Optional

@dataclass
class ATSMetadata:
    layout: Optional[str] = "single_column"
    pages: int = 1
    columns: int = 1
    tables: int = 0
    images: int = 0
    text_boxes: int = 0
    header_detected: bool = False
    footer_detected: bool = False
    fonts: List[str] = field(default_factory=list)
    font_sizes: List[float] = field(default_factory=list)
    spacing: Optional[str] = None
    margins: Optional[str] = None
    section_order: List[str] = field(default_factory=list)
    reading_order: Optional[str] = "top_to_bottom"
    ats_safe_layout: bool = True
    parsing_quality: float = 1.0
    file_health: str = "good"
