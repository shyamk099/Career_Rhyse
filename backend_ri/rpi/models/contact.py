"""
ContactIntelligence Dataclasses for Phase 5.1.1 Refinement.
"""

from dataclasses import dataclass, field, asdict
from typing import List, Dict, Any, Optional
from .extraction import ExtractedEntity

@dataclass
class Location:
    """Location entity breakdown."""
    city: Optional[str] = None
    state: Optional[str] = None
    country: Optional[str] = None
    postal_code: Optional[str] = None
    raw_text: str = ""
    is_remote: bool = False
    is_hybrid: bool = False

@dataclass
class ContactCompleteness:
    """Contact Info Completeness Score and breakdown."""
    score: int = 0
    available: List[str] = field(default_factory=list)
    missing: List[str] = field(default_factory=list)

@dataclass
class ContactIntelligence:
    """Structured contact intelligence dataclass."""
    full_name: Optional[ExtractedEntity] = None
    emails: List[ExtractedEntity] = field(default_factory=list)
    phones: List[ExtractedEntity] = field(default_factory=list)
    location: Optional[Location] = None
    linkedin: Optional[ExtractedEntity] = None
    github: Optional[ExtractedEntity] = None
    portfolio: Optional[ExtractedEntity] = None
    website: Optional[ExtractedEntity] = None

    # Coding Profiles
    leetcode: Optional[ExtractedEntity] = None
    hackerrank: Optional[ExtractedEntity] = None
    codechef: Optional[ExtractedEntity] = None
    codeforces: Optional[ExtractedEntity] = None
    atcoder: Optional[ExtractedEntity] = None
    topcoder: Optional[ExtractedEntity] = None
    geeksforgeeks: Optional[ExtractedEntity] = None
    kaggle: Optional[ExtractedEntity] = None
    stackoverflow: Optional[ExtractedEntity] = None

    # Professional Profiles
    medium: Optional[ExtractedEntity] = None
    devto: Optional[ExtractedEntity] = None
    hashnode: Optional[ExtractedEntity] = None

    # Design Profiles
    behance: Optional[ExtractedEntity] = None
    dribbble: Optional[ExtractedEntity] = None

    # Social Profiles
    twitter: Optional[ExtractedEntity] = None
    youtube: Optional[ExtractedEntity] = None

    other_links: List[ExtractedEntity] = field(default_factory=list)
    raw_text: str = ""
    confidence: float = 1.0
    completeness: ContactCompleteness = field(default_factory=ContactCompleteness)

    def to_dict(self) -> Dict[str, Any]:
        """Serializes ContactIntelligence into dictionary."""
        return asdict(self)
