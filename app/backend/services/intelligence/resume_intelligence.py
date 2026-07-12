# resume_intelligence.py
import re
import logging
from dataclasses import dataclass, field
from typing import Dict, List, Set, Optional, Tuple

logger = logging.getLogger(__name__)

@dataclass
class ResumeProfile:
    sections: Dict[str, List[str]] = field(default_factory=dict)
    skills: List[str] = field(default_factory=list)
    technologies: List[str] = field(default_factory=list)
    experience_bullets: List[str] = field(default_factory=list)
    projects: List[str] = field(default_factory=list)
    metrics: List[str] = field(default_factory=list)
    action_verbs: List[str] = field(default_factory=list)
    leadership_indicators: List[str] = field(default_factory=list)
    career_level: str = "MID"          # "ENTRY" | "MID" | "SENIOR" | "LEAD"
    domain: str = "General"
    strengths: List[str] = field(default_factory=list)
    weaknesses: List[str] = field(default_factory=list)
    ats_readiness: str = "MEDIUM"      # "LOW" | "MEDIUM" | "HIGH"

class ResumeIntelligence:
    """
    Extracts deep metadata and structures raw resume text into a ResumeProfile.
    """
    SECTION_HEADERS = {
        "summary": ["summary", "profile", "professional summary", "about"],
        "skills": ["skills", "technical skills", "core competencies", "technologies"],
        "experience": ["experience", "work history", "employment", "professional experience"],
        "projects": ["projects", "personal projects", "academic projects"],
        "education": ["education", "academic history", "degrees"],
        "certifications": ["certifications", "licenses", "courses"]
    }

    STRONG_ACTION_VERBS = {
        "led", "managed", "developed", "implemented", "designed", "built", "created",
        "increased", "reduced", "improved", "delivered", "launched", "optimized",
        "architected", "established", "streamlined", "executed", "drove", "spearheaded"
    }

    def __init__(self, raw_text: str):
        self.raw_text = raw_text
        self.raw_lower = raw_text.lower()

    def analyze(self) -> ResumeProfile:
        sections = self._parse_sections()
        bullets = self._extract_bullets(sections.get("experience", []))
        metrics = self._harvest_metrics(bullets)
        verbs = self._extract_action_verbs(bullets)
        skills, tech = self._extract_skills_and_technologies(sections.get("skills", []))
        leadership = self._detect_leadership(bullets)
        career_lvl = self._determine_career_level(bullets)
        
        # Analyze strengths and weaknesses
        strengths = []
        weaknesses = []
        if len(metrics) >= 3:
            strengths.append("High volume of quantified impact achievements")
        else:
            weaknesses.append("Lack of quantified impact metrics (add percentages, $, or user count)")
            
        if len(verbs) >= len(bullets) * 0.7:
            strengths.append("Strong start with action verbs in experience bullets")
        else:
            weaknesses.append("Underutilized action verbs at the start of bullets")
            
        readiness = "HIGH" if len(weaknesses) == 0 else "MEDIUM" if len(weaknesses) <= 2 else "LOW"

        return ResumeProfile(
            sections=sections,
            skills=skills,
            technologies=tech,
            experience_bullets=bullets,
            projects=sections.get("projects", []),
            metrics=metrics,
            action_verbs=list(verbs),
            leadership_indicators=leadership,
            career_level=career_lvl,
            domain=self._infer_domain(skills),
            strengths=strengths,
            weaknesses=weaknesses,
            ats_readiness=readiness
        )

    def _parse_sections(self) -> Dict[str, List[str]]:
        sections = {k: [] for k in self.SECTION_HEADERS.keys()}
        current_section = None
        
        for line in self.raw_text.splitlines():
            cleaned = line.strip()
            if not cleaned:
                continue
            
            lower_line = cleaned.lower()
            header_matched = False
            for sec, aliases in self.SECTION_HEADERS.items():
                if any(alias == lower_line for alias in aliases):
                    current_section = sec
                    header_matched = True
                    break
            
            if header_matched:
                continue
                
            if current_section:
                sections[current_section].append(cleaned)
                
        return sections

    def _extract_bullets(self, experience_lines: List[str]) -> List[str]:
        bullets = []
        for line in experience_lines:
            stripped = line.strip()
            if re.match(r'^[•\-\*\+►▸▶]\s+.{10,}', stripped):
                bullets.append(stripped.lstrip('•-*+►▸▶ ').strip())
            elif re.match(r'^\d+[\.\\)]\s+.{10,}', stripped):
                bullets.append(re.sub(r'^\d+[\\.\\)]\s+', '', stripped))
            elif len(stripped) > 40 and any(stripped.startswith(w) for w in ["Led", "Managed", "Developed", "Implemented", "Designed", "Built", "Created", "Optimized", "Responsible"]):
                bullets.append(stripped)
        return bullets

    def _harvest_metrics(self, bullets: List[str]) -> List[str]:
        metrics = []
        for b in bullets:
            # Extract percentages, currencies, or time durations
            matches = re.findall(r'\b\d+%\b|\b[\$₹€£]\s*[\d,]+[kKmMbB]?\b|\b\d+\+?\s*(?:years|months|people|users|clients|servers|servers|records)\b', b, re.I)
            if matches:
                metrics.extend(matches)
        return metrics

    def _extract_action_verbs(self, bullets: List[str]) -> Set[str]:
        verbs = set()
        for b in bullets:
            first_word = b.split()[0].lower() if b.split() else ""
            if first_word in self.STRONG_ACTION_VERBS:
                verbs.add(first_word)
        return verbs

    def _extract_skills_and_technologies(self, skills_lines: List[str]) -> Tuple[List[str], List[str]]:
        skills = []
        tech = []
        from services.resume_parser import SKILL_KEYWORDS
        skills_block = " ".join(skills_lines).lower()
        for kw in SKILL_KEYWORDS:
            if re.search(r'\b' + re.escape(kw.lower()) + r'\b', skills_block):
                skills.append(kw)
                # Group cloud/data items into tech
                if kw.lower() in ["aws", "gcp", "azure", "snowflake", "bigquery", "postgres", "sql", "nosql", "spark"]:
                    tech.append(kw)
        return skills, tech

    def _detect_leadership(self, bullets: List[str]) -> List[str]:
        indicators = []
        lead_terms = ["leader", "led", "managed", "spearheaded", "mentored", "coached", "supervised", "directed"]
        for b in bullets:
            if any(term in b.lower() for term in lead_terms):
                indicators.append(b)
        return indicators

    def _determine_career_level(self, bullets: List[str]) -> str:
        # Deduce seniority based on keywords
        b_lower = " ".join(bullets).lower()
        if any(w in b_lower for w in ["principal", "staff", "architect", "lead"]):
            return "LEAD"
        elif any(w in b_lower for w in ["senior", "sr."]):
            return "SENIOR"
        return "MID"

    def _infer_domain(self, skills: List[str]) -> str:
        skills_set = {s.lower() for s in skills}
        if any(s in skills_set for s in ["spark", "bigquery", "snowflake", "etl", "data warehouse", "dw"]):
            return "Data Engineering"
        elif any(s in skills_set for s in ["react", "vue", "angular", "javascript", "typescript", "frontend", "html"]):
            return "Frontend Development"
        elif any(s in skills_set for s in ["kubernetes", "docker", "aws", "gcp", "devops", "jenkins", "terraform"]):
            return "DevOps"
        return "Software Engineering"
