"""
Professional Summary Model.
"""

from dataclasses import dataclass, field
from typing import List, Optional

@dataclass
class Summary:
    text: Optional[str] = None
    keywords: List[str] = field(default_factory=list)
    domain: Optional[str] = None
    confidence: float = 1.0
