"""
Languages Dataclasses for Phase 5.7 Engine.
"""

from dataclasses import dataclass, field, asdict
from typing import List, Dict, Any, Optional
from .extraction import BaseExtractedEntity, ExtractionMetadata

@dataclass
class LanguageCandidate:
    """Intermediate candidate representation before validation."""
    candidate_id: str
    section: str
    raw_text: str = ""
    confidence: float = 1.0

@dataclass
class LanguageEntry:
    """Validated language entry record."""
    language_id: str
    language_name: Optional[BaseExtractedEntity] = None
    reading_proficiency: str = "Unknown"
    writing_proficiency: str = "Unknown"
    speaking_proficiency: str = "Unknown"
    overall_proficiency: str = "Unknown"
    is_native: bool = False
    confidence: float = 1.0
    metadata: Optional[ExtractionMetadata] = None

    def to_dict(self) -> Dict[str, Any]:
        res = asdict(self)
        if self.metadata:
            res["metadata"] = asdict(self.metadata)
        return res

# Backwards compatibility alias
Language = LanguageEntry

@dataclass
class LanguageProfile:
    """Aggregated LanguageProfile metrics."""
    languages_known: List[str] = field(default_factory=list)
    native_languages: List[str] = field(default_factory=list)
    professional_languages: List[str] = field(default_factory=list)
    multilingual: bool = False
    primary_language: Optional[str] = None

@dataclass
class LanguageIntelligence:
    """Master Container for Language Intelligence."""
    languages: List[LanguageEntry] = field(default_factory=list)
    language_profile: LanguageProfile = field(default_factory=LanguageProfile)
    overall_confidence: float = 1.0

    def to_dict(self) -> Dict[str, Any]:
        res = asdict(self)
        res["languages"] = [l.to_dict() if hasattr(l, "to_dict") else l for l in self.languages]
        res["language_profile"] = asdict(self.language_profile)
        return res
