"""
Expanded Document Models with Font Spans and Word Coordinates for PDF/DOCX/TXT Extractors.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional

@dataclass
class Word:
    """Represents a single extracted word with coordinates and font details."""
    text: str
    bbox: Dict[str, float] = field(default_factory=lambda: {"x0": 0.0, "y0": 0.0, "x1": 0.0, "y1": 0.0})
    font_size: float = 0.0
    font_name: Optional[str] = None
    is_bold: bool = False
    is_italic: bool = False

@dataclass
class TextSpan:
    """Represents a formatted text span inside a line."""
    text: str
    bbox: Dict[str, float] = field(default_factory=lambda: {"x0": 0.0, "y0": 0.0, "x1": 0.0, "y1": 0.0})
    font_size: float = 0.0
    font_name: Optional[str] = None
    is_bold: bool = False
    is_italic: bool = False

@dataclass
class ExtractedLine:
    """Line extracted directly from raw format with spans and words."""
    line_id: int
    text: str
    bbox: Dict[str, float] = field(default_factory=lambda: {"x0": 0.0, "y0": 0.0, "x1": 0.0, "y1": 0.0})
    spans: List[TextSpan] = field(default_factory=list)
    words: List[Word] = field(default_factory=list)

@dataclass
class Page:
    """Represents a single extracted document page."""
    page_number: int
    text: str
    lines: List[str] = field(default_factory=list)
    words: List[str] = field(default_factory=list)
    character_count: int = 0
    word_count: int = 0
    coordinates: List[Dict[str, Any]] = field(default_factory=list)
    extracted_lines: List[ExtractedLine] = field(default_factory=list)
    extracted_words: List[Word] = field(default_factory=list)
    width: float = 612.0
    height: float = 792.0

@dataclass
class DocumentMetadata:
    """Basic document metadata extracted from header or properties."""
    title: Optional[str] = None
    author: Optional[str] = None
    producer: Optional[str] = None
    creation_date: Optional[str] = None
    file_type: Optional[str] = None
    file_size_bytes: int = 0
    encoding: str = "utf-8"
    custom_properties: Dict[str, Any] = field(default_factory=dict)

@dataclass
class Document:
    """Base document representation."""
    file_path: str
    file_type: str
    metadata: DocumentMetadata = field(default_factory=DocumentMetadata)

@dataclass
class TextDocument(Document):
    """Complete extracted text document object."""
    raw_text: str = ""
    pages: List[Page] = field(default_factory=list)
    paragraphs: List[str] = field(default_factory=list)
    lines: List[str] = field(default_factory=list)
    words: List[str] = field(default_factory=list)
    character_count: int = 0
    word_count: int = 0
    page_count: int = 0
