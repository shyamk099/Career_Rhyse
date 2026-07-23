"""
Normalized Data Models with ID-based References for RPI Layout Analysis Engine.
"""

from dataclasses import dataclass, field, asdict
from typing import List, Dict, Any, Optional

@dataclass
class BoundingBox:
    """Bounding box geometry with center points."""
    x0: float = 0.0
    y0: float = 0.0
    x1: float = 0.0
    y1: float = 0.0
    width: float = 0.0
    height: float = 0.0
    center_x: float = 0.0
    center_y: float = 0.0

@dataclass
class Word:
    """Word model containing text, bounding box, and font properties."""
    word_id: str
    text: str
    bounding_box: BoundingBox = field(default_factory=BoundingBox)
    font_size: float = 0.0
    font_name: Optional[str] = None
    bold: bool = False
    italic: bool = False

@dataclass
class TextLine:
    """Text line model with ID references to words."""
    line_id: str
    paragraph_id: str = ""
    text: str = ""
    bounding_box: BoundingBox = field(default_factory=BoundingBox)
    font_size: float = 0.0
    font_name: Optional[str] = None
    bold: bool = False
    italic: bool = False
    alignment: str = "left"
    confidence: float = 1.0
    word_ids: List[str] = field(default_factory=list)
    words: List[Word] = field(default_factory=list)

@dataclass
class Paragraph:
    """Paragraph model with ID references to lines."""
    paragraph_id: str
    block_id: str = ""
    column_id: int = 0
    text: str = ""
    line_ids: List[str] = field(default_factory=list)
    lines: List[TextLine] = field(default_factory=list)
    bounding_box: BoundingBox = field(default_factory=BoundingBox)

@dataclass
class FontStatistics:
    """Font metrics analysis for a page or document."""
    avg_font_size: float = 10.0
    max_font_size: float = 10.0
    min_font_size: float = 10.0
    dominant_font: str = "Helvetica"
    dominant_font_size: float = 10.0
    bold_ratio: float = 0.0
    italic_ratio: float = 0.0

@dataclass
class TextBlock:
    """Refined visual block containing ID references to paragraphs and lines."""
    block_id: str
    page_number: int = 1
    column_id: int = 0
    block_type: str = "TEXT"  # TEXT, HEADING, TABLE, IMAGE, HEADER, FOOTER, LIST, UNKNOWN
    bounding_box: BoundingBox = field(default_factory=BoundingBox)
    center_x: float = 0.0
    center_y: float = 0.0
    text: str = ""
    paragraph_ids: List[str] = field(default_factory=list)
    paragraphs: List[Paragraph] = field(default_factory=list)
    line_ids: List[str] = field(default_factory=list)
    lines: List[TextLine] = field(default_factory=list)
    font_statistics: FontStatistics = field(default_factory=FontStatistics)
    line_count: int = 0
    word_count: int = 0
    reading_order_index: int = 0
    confidence: float = 1.0
    heading_score: float = 0.0
    is_heading_candidate: bool = False

@dataclass
class TableMetadata:
    """Table metadata and visual layout bounding box."""
    bounding_box: BoundingBox = field(default_factory=BoundingBox)
    estimated_rows: int = 0
    estimated_columns: int = 0
    confidence: float = 1.0

@dataclass
class ImageMetadata:
    """Image element detection metadata."""
    image_count: int = 0
    bounding_box: BoundingBox = field(default_factory=BoundingBox)
    page_number: int = 1

@dataclass
class WhitespaceMetrics:
    """Whitespace and spatial spacing metrics."""
    vertical_spacing: float = 0.0
    horizontal_spacing: float = 0.0
    margin_sizes: Dict[str, float] = field(default_factory=lambda: {"top": 36.0, "bottom": 36.0, "left": 36.0, "right": 36.0})
    content_density: float = 0.0

@dataclass
class ReadingOrder:
    """Reading order flow and sequence list."""
    order_type: str = "top_to_bottom"
    sequence: List[str] = field(default_factory=list)  # ordered list of block_ids

@dataclass
class LayoutMetadata:
    """Complete layout analysis metadata."""
    column_count: int = 1
    column_boundaries: List[Dict[str, float]] = field(default_factory=list)
    column_widths: List[float] = field(default_factory=list)
    column_confidence: float = 1.0
    font_statistics: FontStatistics = field(default_factory=FontStatistics)
    whitespace: WhitespaceMetrics = field(default_factory=WhitespaceMetrics)
    tables: List[TableMetadata] = field(default_factory=list)
    images: List[ImageMetadata] = field(default_factory=list)
    headers: List[str] = field(default_factory=list)
    footers: List[str] = field(default_factory=list)
    heading_candidates: List[Dict[str, Any]] = field(default_factory=list)

@dataclass
class PageLayout:
    """Visual page layout representation."""
    page_number: int
    width: float = 612.0
    height: float = 792.0
    margins: Dict[str, float] = field(default_factory=lambda: {"top": 36.0, "bottom": 36.0, "left": 36.0, "right": 36.0})
    block_ids: List[str] = field(default_factory=list)
    blocks: List[TextBlock] = field(default_factory=list)
    paragraphs: List[Paragraph] = field(default_factory=list)
    lines: List[TextLine] = field(default_factory=list)
    words: List[Word] = field(default_factory=list)
    reading_order: ReadingOrder = field(default_factory=ReadingOrder)
    metadata: LayoutMetadata = field(default_factory=LayoutMetadata)

@dataclass
class LayoutDocument:
    """Normalized visual representation of document layout."""
    file_path: str
    file_type: str
    page_count: int = 1
    pages: List[PageLayout] = field(default_factory=list)
    metadata: LayoutMetadata = field(default_factory=LayoutMetadata)
    global_metadata: LayoutMetadata = field(default_factory=LayoutMetadata)
    heading_candidates: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """Serializes complete LayoutDocument model into dictionary."""
        return asdict(self)
