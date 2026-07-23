"""
Confidence Scores Model.
"""

from dataclasses import dataclass

@dataclass
class Confidence:
    overall: float = 1.0
    candidate: float = 1.0
    experience: float = 1.0
    education: float = 1.0
    projects: float = 1.0
    skills: float = 1.0
    timeline: float = 1.0
    layout: float = 1.0
