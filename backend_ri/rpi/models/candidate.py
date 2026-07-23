"""
Candidate Model.
"""

from dataclasses import dataclass, field
from typing import Optional, Dict, Any

@dataclass
class FieldValue:
    value: Optional[str] = None
    confidence: float = 1.0
    source: Optional[str] = None

@dataclass
class Candidate:
    candidate_id: Optional[str] = None
    full_name: FieldValue = field(default_factory=FieldValue)
    first_name: FieldValue = field(default_factory=FieldValue)
    last_name: FieldValue = field(default_factory=FieldValue)
    email: FieldValue = field(default_factory=FieldValue)
    phone: FieldValue = field(default_factory=FieldValue)
    location: FieldValue = field(default_factory=FieldValue)
    linkedin: FieldValue = field(default_factory=FieldValue)
    github: FieldValue = field(default_factory=FieldValue)
    portfolio: FieldValue = field(default_factory=FieldValue)
    website: FieldValue = field(default_factory=FieldValue)
    nationality: FieldValue = field(default_factory=FieldValue)
    current_company: FieldValue = field(default_factory=FieldValue)
    current_designation: FieldValue = field(default_factory=FieldValue)
    total_experience_years: FieldValue = field(default_factory=FieldValue)
    headline: FieldValue = field(default_factory=FieldValue)
    availability: FieldValue = field(default_factory=FieldValue)
