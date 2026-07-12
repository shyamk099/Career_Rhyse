# jd_intelligence.py
import re
import logging
from dataclasses import dataclass, field
from typing import List, Optional

logger = logging.getLogger(__name__)

@dataclass
class JdProfile:
    required_skills: List[str] = field(default_factory=list)
    preferred_skills: List[str] = field(default_factory=list)
    responsibilities: List[str] = field(default_factory=list)
    technologies: List[str] = field(default_factory=list)
    industry: str = "Technology"
    leadership_required: bool = False
    seniority: str = "MID"              # "ENTRY" | "MID" | "SENIOR" | "LEAD"
    keywords: List[str] = field(default_factory=list)
    title: str = ""

class JdIntelligence:
    """
    Extracts structured requirements and profile data from Job Descriptions.
    """
    def __init__(self, raw_text: str):
        self.raw_text = raw_text
        self.raw_lower = raw_text.lower()

    def analyze(self) -> JdProfile:
        title = self._extract_title()
        required, preferred = self._segment_skills()
        tech = self._extract_technologies(required + preferred)
        responsibilities = self._extract_responsibilities()
        
        leadership = any(term in self.raw_lower for term in ["lead", "manager", "mentor", "supervise", "coordinate", "manage"])
        seniority = "MID"
        if any(term in self.raw_lower for term in ["senior", "sr.", "principal", "staff", "lead"]):
            seniority = "SENIOR"
        elif any(term in self.raw_lower for term in ["junior", "jr.", "intern", "associate", "entry"]):
            seniority = "ENTRY"

        return JdProfile(
            required_skills=required,
            preferred_skills=preferred,
            responsibilities=responsibilities,
            technologies=tech,
            leadership_required=leadership,
            seniority=seniority,
            keywords=required + preferred,
            title=title
        )

    def _extract_title(self) -> str:
        # Check first line or "Role:"/"Title:" prefixes
        lines = self.raw_text.splitlines()
        for line in lines[:3]:
            title_match = re.search(r'(?:role|title|position)\s*:\s*(.+)', line, re.I)
            if title_match:
                return title_match.group(1).strip()
        # Fallback to the first non-empty line
        for line in lines:
            if line.strip():
                return line.strip()
        return "Target Position"

    def _segment_skills(self) -> tuple[List[str], List[str]]:
        required = []
        preferred = []
        from services.resume_parser import SKILL_KEYWORDS
        
        # Split text into required sections vs preferred sections if headers exist
        req_text = self.raw_lower
        pref_text = ""
        
        pref_match = re.search(r'(?:preferred|plus|nice to have|desired|bonus)\b.*', self.raw_lower, re.DOTALL)
        if pref_match:
            pref_text = pref_match.group(0)
            req_text = self.raw_lower.replace(pref_text, "")
            
        for kw in SKILL_KEYWORDS:
            kw_clean = kw.lower()
            pattern = r'\b' + re.escape(kw_clean) + r'\b'
            if re.search(pattern, req_text):
                required.append(kw)
            elif pref_text and re.search(pattern, pref_text):
                preferred.append(kw)
                
        return required, preferred

    def _extract_technologies(self, keywords: List[str]) -> List[str]:
        # Filter technology keys specifically
        tech_terms = {"aws", "gcp", "azure", "snowflake", "bigquery", "postgres", "sql", "nosql", "spark", "python", "java", "scala"}
        return [kw for kw in keywords if kw.lower() in tech_terms]

    def _extract_responsibilities(self) -> List[str]:
        # Find lines starting with bullets or common verbs inside responsibility sections
        responsibilities = []
        lines = self.raw_text.splitlines()
        for line in lines:
            stripped = line.strip()
            if re.match(r'^[•\-\*\+►▸▶]\s+.{15,}', stripped):
                responsibilities.append(stripped.lstrip('•-*+►▸▶ ').strip())
        return responsibilities[:8]
