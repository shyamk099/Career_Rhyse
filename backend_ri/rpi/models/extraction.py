"""
Unified BaseExtractedEntity and ExtractionMetadata Dataclasses.
"""

from dataclasses import dataclass, field, asdict
from typing import Dict, Any, Optional, List

@dataclass
class ExtractionMetadata:
    """Reusable metadata for extracted entities across all RPI phases."""
    confidence: float = 1.0
    source: str = "regex"  # regex, url_pattern, heuristic, dictionary, rule_engine
    extractor: str = "BaseExtractor"
    rule: str = ""
    normalized: bool = True
    validated: bool = True
    matched_pattern: Optional[str] = None
    normalization_applied: Optional[str] = None
    validation_messages: List[str] = field(default_factory=list)

@dataclass
class BaseExtractedEntity:
    """Unified base extracted entity model inherited by all phase entities."""
    value: str
    entity_id: str = ""
    raw: Optional[str] = None
    normalized_value: Optional[str] = None
    alternate_formats: List[str] = field(default_factory=list)
    metadata: ExtractionMetadata = field(default_factory=ExtractionMetadata)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

# Alias ExtractedEntity to BaseExtractedEntity for backwards compatibility
ExtractedEntity = BaseExtractedEntity
