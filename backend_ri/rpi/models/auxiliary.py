"""
Achievement, Language, Publication, Award Models.
"""

from dataclasses import dataclass, field
from typing import List, Optional

@dataclass
class Achievement:
    description: Optional[str] = None
    metrics: List[str] = field(default_factory=list)
    impact: Optional[str] = None
    confidence: float = 1.0

@dataclass
class Language:
    language: Optional[str] = None
    proficiency: Optional[str] = None
    confidence: float = 1.0

@dataclass
class Publication:
    title: Optional[str] = None
    publisher: Optional[str] = None
    year: Optional[int] = None
    doi: Optional[str] = None
    url: Optional[str] = None
    confidence: float = 1.0

@dataclass
class Award:
    title: Optional[str] = None
    organization: Optional[str] = None
    date: Optional[str] = None
    description: Optional[str] = None
    confidence: float = 1.0
