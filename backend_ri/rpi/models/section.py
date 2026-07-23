"""
Production Section Dataclass Models for Phase 4 Final Polish.
Conforms strictly to structural responsibilities.
"""

from dataclasses import dataclass, field, asdict
from typing import List, Dict, Any, Optional
from .layout import BoundingBox

@dataclass
class SectionScore:
    """Detailed 15-signal scoring diagnostics for heading blocks."""
    score: float = 0.0
    confidence: float = 0.0
    confidence_breakdown: Dict[str, float] = field(default_factory=dict)
    matched_rules: List[str] = field(default_factory=list)
    failed_rules: List[str] = field(default_factory=list)
    detection_reasons: List[str] = field(default_factory=list)

@dataclass
class SectionExplanation:
    """Explainability engine data for section classification."""
    summary: str = ""
    reasons: List[str] = field(default_factory=list)
    matched_rules: List[str] = field(default_factory=list)
    failed_rules: List[str] = field(default_factory=list)
    confidence_breakdown: Dict[str, float] = field(default_factory=dict)

@dataclass
class SectionStatistics:
    """Pure structural statistics for a section."""
    block_count: int = 0
    paragraph_count: int = 0
    line_count: int = 0
    word_count: int = 0
    character_count: int = 0
    average_font_size: float = 10.0
    average_line_spacing: float = 1.0

@dataclass
class ReadingOrderMetadata:
    """Reading order boundary metadata."""
    start_reading_order: int = 0
    end_reading_order: int = 0

@dataclass
class SectionOrderMetadata:
    """Simplified layout sequence metadata."""
    section_index: int = 0
    previous_section: Optional[str] = None
    next_section: Optional[str] = None

@dataclass
class DetectionMetadata:
    """Metadata regarding heading detection origin."""
    detected_by: str = "HeadingDictionary"
    dictionary_alias: str = ""
    canonical_type: str = "UNKNOWN"
    detected_at: str = "Phase4"

@dataclass
class ResumeSection:
    """Represents an isolated semantic section of the resume."""
    section_id: str
    parent_section_id: Optional[str] = None
    child_sections: List[str] = field(default_factory=list)
    section_type: str = "UNKNOWN"  # CONTACT, HEADER, SUMMARY, EXPERIENCE, EDUCATION, SKILLS, PROJECTS, CERTIFICATIONS, LANGUAGES, ACHIEVEMENTS, PUBLICATIONS, VOLUNTEERING, INTERESTS, REFERENCES, OTHER, UNKNOWN
    title: str = "Unknown Section"
    heading_block_id: Optional[str] = None
    start_block_id: Optional[str] = None
    end_block_id: Optional[str] = None
    block_ids: List[str] = field(default_factory=list)
    paragraph_ids: List[str] = field(default_factory=list)
    line_ids: List[str] = field(default_factory=list)
    bounding_box: BoundingBox = field(default_factory=BoundingBox)
    page_numbers: List[int] = field(default_factory=lambda: [1])
    start_page: int = 1
    end_page: int = 1
    column_ids: List[int] = field(default_factory=lambda: [0])
    reading_order_start: int = 0
    reading_order_end: int = 0
    confidence: float = 1.0
    explanation: SectionExplanation = field(default_factory=SectionExplanation)
    statistics: SectionStatistics = field(default_factory=SectionStatistics)
    reading_order_metadata: ReadingOrderMetadata = field(default_factory=ReadingOrderMetadata)
    section_order_metadata: SectionOrderMetadata = field(default_factory=SectionOrderMetadata)
    detection_metadata: DetectionMetadata = field(default_factory=DetectionMetadata)
    detection_reason: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """Serializes ResumeSection into dictionary."""
        return asdict(self)
