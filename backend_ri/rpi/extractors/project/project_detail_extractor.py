"""
Specialized Project Name, Role, Date, Tech, Domain, Type, and Link Extractors.
"""

import re
from typing import List, Dict, Any, Optional, Tuple
from ...models.extraction import BaseExtractedEntity, ExtractionMetadata
from ...models.skills import SkillsIntelligence

YEAR_RANGE_REGEX = r"\b(20\d{2}|19\d{2})\s*(?:to|-|–|—|\s)\s*(present|current|expected\s+20\d{2}|20\d{2}|19\d{2})\b"

class ProjectNameExtractor:
    """Extracts project titles from candidate text headings."""

    def extract_name(self, block_text: str, idx: int) -> Optional[BaseExtractedEntity]:
        lines = [l.strip() for l in block_text.splitlines() if l.strip() and l.strip().upper() not in ("PROJECTS", "ACADEMIC PROJECTS", "SKILLS", "EXPERIENCE")]
        if not lines:
            return None

        first_line = lines[0]
        # Clean title e.g. "Project 1: Real-Time Data Pipeline" or "Smart ATS Engine"
        clean = re.sub(r"^(?:project\s*\d*[:\s-]*|title[:\s-]*)", "", first_line, flags=re.IGNORECASE).strip()
        if not clean:
            clean = first_line

        meta = ExtractionMetadata(confidence=0.90, source="heading_heuristic", extractor="ProjectNameExtractor")
        return BaseExtractedEntity(
            entity_id=f"proj_name_{idx:03d}",
            value=clean,
            raw=first_line,
            normalized_value=clean.title(),
            metadata=meta,
        )

class ProjectRoleExtractor:
    """Extracts candidate's role in the project."""

    ROLES = ["lead data engineer", "lead developer", "data engineer", "backend engineer", "ml engineer", "research assistant", "intern", "team lead", "contributor", "owner", "developer"]

    def extract_role(self, block_text: str, idx: int) -> Optional[BaseExtractedEntity]:
        lower = block_text.lower()
        for r in self.ROLES:
            if r in lower:
                meta = ExtractionMetadata(confidence=0.90, source="dictionary", extractor="ProjectRoleExtractor")
                return BaseExtractedEntity(
                    entity_id=f"proj_role_{idx:03d}",
                    value=r.title(),
                    raw=r,
                    normalized_value=r.title(),
                    metadata=meta,
                )
        return None

class ProjectDateExtractor:
    """Extracts project start/end dates and calculates duration."""

    def extract_dates(self, block_text: str, idx: int) -> Tuple[Optional[BaseExtractedEntity], Optional[BaseExtractedEntity], bool, int]:
        match = re.search(YEAR_RANGE_REGEX, block_text, re.IGNORECASE)
        if not match:
            yr_match = re.search(r"\b(20\d{2}|19\d{2})\b", block_text)
            if yr_match:
                yr = yr_match.group(1)
                end_ent = BaseExtractedEntity(
                    entity_id=f"proj_end_date_{idx:03d}",
                    value=f"{yr}-05",
                    raw=yr,
                    normalized_value=f"{yr}-05",
                    metadata=ExtractionMetadata(confidence=0.85, source="regex", extractor="ProjectDateExtractor"),
                )
                return None, end_ent, False, 6
            return None, None, False, 0

        y1, y2_raw = match.groups()
        start_norm = f"{y1}-01"
        is_current = "present" in y2_raw.lower() or "current" in y2_raw.lower()

        if is_current:
            end_norm = "Present"
            duration = (2026 - int(y1)) * 12
        else:
            y2_digit = re.search(r"\d{4}", y2_raw)
            y2_val = y2_digit.group(0) if y2_digit else y1
            end_norm = f"{y2_val}-05"
            duration = max(3, (int(y2_val) - int(y1)) * 12)

        start_ent = BaseExtractedEntity(
            entity_id=f"proj_start_date_{idx:03d}",
            value=start_norm,
            raw=y1,
            normalized_value=start_norm,
            metadata=ExtractionMetadata(confidence=0.90, source="regex", extractor="ProjectDateExtractor"),
        )
        end_ent = BaseExtractedEntity(
            entity_id=f"proj_end_date_{idx:03d}",
            value=end_norm,
            raw=y2_raw,
            normalized_value=end_norm,
            metadata=ExtractionMetadata(confidence=0.90, source="regex", extractor="ProjectDateExtractor"),
        )

        return start_ent, end_ent, is_current, duration

class ProjectTechnologyExtractor:
    """Extracts technologies used, linking directly to canonical skills from Skills Intelligence."""

    TECH_DICTIONARY = {
        "Python": [r"\bpython\b", r"\bpython3\b", r"\bpy\b"],
        "React": [r"\breact\b", r"\breact\.?js\b"],
        "PySpark": [r"\bpyspark\b"],
        "Apache Spark": [r"\bapache spark\b", r"\bspark\b"],
        "Kafka": [r"\bkafka\b"],
        "PostgreSQL": [r"\bpostgresql\b", r"\bpostgres\b"],
        "AWS": [r"\baws\b", r"\bamazon web services\b", r"\bec2\b"],
        "Docker": [r"\bdocker\b"],
        "Java": [r"\bjava\b"],
    }

    def extract_technologies(self, block_text: str, idx: int, skills_intel: Optional[SkillsIntelligence] = None) -> List[BaseExtractedEntity]:
        found_techs: List[BaseExtractedEntity] = []
        lower_text = block_text.lower()
        seen_techs = set()
        count = 1

        # 1. Match from TECH_DICTIONARY
        for canon_name, pat_list in self.TECH_DICTIONARY.items():
            if canon_name not in seen_techs and any(re.search(pat, lower_text) for pat in pat_list):
                meta = ExtractionMetadata(confidence=0.95, source="canonical_skill_link", extractor="ProjectTechnologyExtractor")
                found_techs.append(BaseExtractedEntity(
                    entity_id=f"proj_tech_{idx:03d}_{count:02d}",
                    value=canon_name,
                    raw=canon_name,
                    normalized_value=canon_name,
                    metadata=meta,
                ))
                seen_techs.add(canon_name)
                count += 1

        # 2. Match from skills_intel
        if skills_intel and skills_intel.skills:
            for s in skills_intel.skills:
                s_name = s.skill_name
                if s_name not in seen_techs and re.search(r"\b" + re.escape(s_name.lower()) + r"\b", lower_text):
                    meta = ExtractionMetadata(confidence=0.95, source="canonical_skill_link", extractor="ProjectTechnologyExtractor")
                    found_techs.append(BaseExtractedEntity(
                        entity_id=f"proj_tech_{idx:03d}_{count:02d}",
                        value=s_name,
                        raw=s_name,
                        normalized_value=s_name,
                        metadata=meta,
                    ))
                    seen_techs.add(s_name)
                    count += 1

        return found_techs

class ProjectDomainClassifier:
    """Classifies project domain (Data Engineering, Machine Learning, Cloud & DevOps, Full Stack)."""

    def __init__(self, domain_map: Dict[str, List[str]]) -> None:
        self.domain_map = domain_map

    def classify_domain(self, block_text: str, idx: int) -> Optional[BaseExtractedEntity]:
        lower = block_text.lower()
        for dom, kws in self.domain_map.items():
            if any(re.search(r"\b" + re.escape(kw) + r"\b", lower) for kw in kws):
                meta = ExtractionMetadata(confidence=0.90, source="dictionary", extractor="ProjectDomainClassifier")
                return BaseExtractedEntity(
                    entity_id=f"proj_domain_{idx:03d}",
                    value=dom,
                    raw=dom,
                    normalized_value=dom,
                    metadata=meta,
                )
        return None

class ProjectTypeClassifier:
    """Classifies project type (Academic, Professional, Capstone, Personal)."""

    def __init__(self, type_map: Dict[str, List[str]]) -> None:
        self.type_map = type_map

    def classify_type(self, block_text: str, section_type: str, idx: int) -> BaseExtractedEntity:
        lower = block_text.lower()
        if "academic" in section_type.lower():
            p_type = "Academic Project"
        elif "capstone" in lower:
            p_type = "Capstone Project"
        elif "academic" in lower or "university" in lower or "college" in lower:
            p_type = "Academic Project"
        elif "personal" in lower or "hobby" in lower:
            p_type = "Personal Project"
        else:
            p_type = "Professional Project"

        meta = ExtractionMetadata(confidence=0.90, source="rule_engine", extractor="ProjectTypeClassifier")
        return BaseExtractedEntity(
            entity_id=f"proj_type_{idx:03d}",
            value=p_type,
            raw=p_type,
            normalized_value=p_type,
            metadata=meta,
        )

class ProjectLinkExtractor:
    """Extracts GitHub, GitLab, and Live Demo URLs."""

    def extract_links(self, block_text: str, idx: int) -> Tuple[Optional[BaseExtractedEntity], Optional[BaseExtractedEntity]]:
        gh_match = re.search(r"https?://(?:www\.)?github\.com/[^\s]+", block_text, re.IGNORECASE)
        live_match = re.search(r"https?://(?!github\.com)[^\s]+", block_text, re.IGNORECASE)

        gh_ent = BaseExtractedEntity(
            entity_id=f"proj_gh_url_{idx:03d}",
            value=gh_match.group(0),
            raw=gh_match.group(0),
            normalized_value=gh_match.group(0),
            metadata=ExtractionMetadata(confidence=0.95, source="regex", extractor="ProjectLinkExtractor")
        ) if gh_match else None

        live_ent = BaseExtractedEntity(
            entity_id=f"proj_live_url_{idx:03d}",
            value=live_match.group(0),
            raw=live_match.group(0),
            normalized_value=live_match.group(0),
            metadata=ExtractionMetadata(confidence=0.95, source="regex", extractor="ProjectLinkExtractor")
        ) if live_match else None

        return gh_ent, live_ent
