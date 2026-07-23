"""
Master Modular SkillExtractor Component for Phase 5.4.
Orchestrates candidate building, alias normalization, classification, frequency mapping, and SkillProfile generation.
"""

import os
import re
import json
from typing import List, Dict, Any, Tuple
from ...models.layout import LayoutDocument
from ...models.section import ResumeSection
from ...models.skills import SkillsIntelligence, SkillEntry, SkillProfile, SkillCandidate
from ...models.extraction import ExtractionMetadata
from .skill_candidate_builder import SkillCandidateBuilder
from .skill_classifier import SkillClassifier, SkillNormalizer, SkillLevelEstimator, SkillSourceMapper
from ...utils.logger import setup_logger

logger = setup_logger("RPI.SkillExtractor")

RESOURCES_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "resources"))

class SkillExtractor:
    """Orchestrates Phase 5.4 Skills Intelligence Engine."""

    def __init__(self) -> None:
        self.candidate_builder = SkillCandidateBuilder()

        # Load resources
        prog_langs = self._load_list("programming_languages.json")
        frameworks = self._load_list("frameworks.json")
        cloud = self._load_list("cloud_platforms.json")
        databases = self._load_list("databases.json")
        devops = self._load_list("devops_tools.json")
        tech_skills = self._load_list("technical_skills.json")
        soft_skills = self._load_list("soft_skills.json")
        alias_map = self._load_dict("skill_aliases.json")

        self.categories_dict = {
            "Programming Languages": prog_langs,
            "Frameworks": frameworks,
            "Cloud Platforms": cloud,
            "Databases": databases,
            "DevOps": devops,
            "Data Engineering": tech_skills,
            "Soft Skills": soft_skills,
        }

        # Build dictionary for full-text mining across Experience/Summary/Projects
        self.dictionary_skills = []
        for cat_list in self.categories_dict.values():
            self.dictionary_skills.extend(cat_list)
        self.dictionary_skills.extend(alias_map.keys())

        self.normalizer = SkillNormalizer(alias_map)
        self.classifier = SkillClassifier(self.categories_dict)
        self.level_estimator = SkillLevelEstimator()
        self.source_mapper = SkillSourceMapper()

    def _load_list(self, filename: str) -> List[str]:
        try:
            path = os.path.join(RESOURCES_DIR, filename)
            if os.path.exists(path):
                with open(path, "r", encoding="utf-8") as f:
                    return json.load(f)
        except Exception as e:
            logger.warning(f"Failed to load resource list {filename}: {str(e)}")
        return []

    def _load_dict(self, filename: str) -> Dict[str, str]:
        try:
            path = os.path.join(RESOURCES_DIR, filename)
            if os.path.exists(path):
                with open(path, "r", encoding="utf-8") as f:
                    return json.load(f)
        except Exception as e:
            logger.warning(f"Failed to load resource dict {filename}: {str(e)}")
        return {}

    def extract(self, layout_doc: LayoutDocument, sections: List[ResumeSection], total_exp_months: int = 0) -> SkillsIntelligence:
        logger.info(f"SkillExtractor processing skills across all sections for: {layout_doc.file_path}")

        candidates: List[SkillCandidate] = self.candidate_builder.build_candidates(layout_doc, sections)
        skill_mentions: Dict[str, List[Tuple[str, str]]] = {}

        for cand in candidates:
            if cand.section == "Skills":
                # Candidate raw_value is explicit skill token
                norm_name, raw_orig = self.normalizer.normalize_skill(cand.raw_value)
                if len(norm_name) >= 2:
                    skill_mentions.setdefault(norm_name, []).append(("Skills", raw_orig))
            else:
                # Search candidate text for dictionary skill keywords
                lower_text = cand.source_text.lower()
                for dict_s in sorted(set(self.dictionary_skills), key=len, reverse=True):
                    pat = r"\b" + re.escape(dict_s.lower()) + r"\b"
                    if re.search(pat, lower_text):
                        norm_name, raw_orig = self.normalizer.normalize_skill(dict_s)
                        skill_mentions.setdefault(norm_name, []).append((cand.section, raw_orig))

        entries: List[SkillEntry] = []
        skill_counter = 1

        for norm_name, raw_tuples in skill_mentions.items():
            sources, count = self.source_mapper.map_sources(raw_tuples)
            raw_aliases = list(dict.fromkeys([r for _, r in raw_tuples]))
            category = self.classifier.classify(norm_name)
            prof = self.level_estimator.estimate_level(count, sources, total_exp_months)

            meta = ExtractionMetadata(
                confidence=0.98 if "Skills" in sources else 0.88,
                source="dictionary" if "Skills" in sources else "text_mining",
                extractor="SkillExtractor",
                rule="ExactMatch"
            )

            entry = SkillEntry(
                skill_id=f"skill_{skill_counter:03d}",
                skill_name=norm_name,
                normalized_skill=norm_name,
                category=category,
                aliases=raw_aliases,
                proficiency=prof,
                inferred_years=round(total_exp_months / 12.0, 1) if total_exp_months > 0 else None,
                mentioned_count=count,
                confidence=meta.confidence,
                source_locations=sources,
                metadata=meta,
            )
            entries.append(entry)
            skill_counter += 1

        # Generate SkillProfile summary
        prog_langs = [e.skill_name for e in entries if e.category == "Programming Languages"]
        frameworks = [e.skill_name for e in entries if e.category == "Frameworks"]
        databases = [e.skill_name for e in entries if e.category == "Databases"]
        cloud_skills = [e.skill_name for e in entries if e.category == "Cloud Platforms"]
        soft_skills = [e.skill_name for e in entries if e.category == "Soft Skills"]
        tech_skills = [e.skill_name for e in entries if e.category != "Soft Skills"]
        tools = [e.skill_name for e in entries if e.category in ("DevOps", "Tools")]

        top_skills = [e.skill_name for e in sorted(entries, key=lambda x: x.mentioned_count, reverse=True)[:5]]

        primary_domain = "General Software Engineering"
        if len(prog_langs) >= 2 and len(frameworks) >= 2:
            primary_domain = "Full Stack Development"
        elif len(databases) >= 2 or any(s in [e.skill_name for e in entries] for s in ["Apache Spark", "PySpark", "Kafka", "Hadoop"]):
            primary_domain = "Data Engineering"
        elif len(cloud_skills) >= 2 or any(s in [e.skill_name for e in entries] for s in ["Docker", "Kubernetes", "Terraform"]):
            primary_domain = "Cloud & DevOps"

        profile = SkillProfile(
            total_skills=len(entries),
            technical_skills=len(tech_skills),
            soft_skills=len(soft_skills),
            cloud_skills=len(cloud_skills),
            programming_languages=prog_langs,
            frameworks=frameworks,
            databases=databases,
            tools=tools,
            top_skills=top_skills,
            primary_domain=primary_domain,
        )

        avg_conf = (sum(e.confidence for e in entries) / len(entries)) if entries else 1.0

        return SkillsIntelligence(
            skills=entries,
            skill_profile=profile,
            overall_confidence=round(avg_conf, 2),
        )
