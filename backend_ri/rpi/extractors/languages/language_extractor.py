"""
Language Candidate Builder, Extractor, Classifier, Normalizer & Validator Components for Phase 5.7.
"""

import os
import re
import json
from typing import List, Dict, Any, Tuple, Optional
from ...models.layout import LayoutDocument, TextBlock
from ...models.section import ResumeSection
from ...models.languages import LanguageIntelligence, LanguageEntry, LanguageProfile, LanguageCandidate
from ...models.extraction import BaseExtractedEntity, ExtractionMetadata
from ...utils.logger import setup_logger

logger = setup_logger("RPI.LanguageExtractor")

RESOURCES_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "resources"))

class LanguageCandidateBuilder:
    """Splits LANGUAGES section blocks or extracts language candidates from all text blocks."""

    def split_into_candidates(self, blocks: List[TextBlock]) -> List[LanguageCandidate]:
        candidates: List[LanguageCandidate] = []
        for idx, b in enumerate(blocks, start=1):
            b_text = b.text.strip()
            if len(b_text) > 2:
                candidates.append(LanguageCandidate(
                    candidate_id=f"lang_cand_{idx:03d}",
                    section="LANGUAGES",
                    raw_text=b_text,
                    confidence=0.95,
                ))
        return candidates

class LanguageProficiencyClassifier:
    """Classifies proficiency levels (Native, Fluent, Professional, Intermediate, Basic, Unknown)."""

    def __init__(self, proficiency_map: Dict[str, List[str]]) -> None:
        self.proficiency_map = proficiency_map

    def classify_proficiency(self, text: str) -> Tuple[str, bool]:
        lower = text.lower()
        is_native = "native" in lower or "mother tongue" in lower

        for level, keywords in self.proficiency_map.items():
            if any(re.search(r"\b" + re.escape(kw) + r"\b", lower) for kw in keywords):
                return level, is_native

        return ("Native" if is_native else "Professional"), is_native

class LanguageNormalizer:
    """Normalizes language names."""

    def normalize(self, lang_intel: LanguageIntelligence) -> Tuple[LanguageIntelligence, int]:
        changes = 0
        for entry in lang_intel.languages:
            if entry.language_name and entry.language_name.value:
                entry.language_name.normalized_value = entry.language_name.value.strip().title()
                changes += 1
        return lang_intel, changes

class LanguageValidator:
    """Validates language entries and generates non-blocking warnings."""

    def validate(self, lang_intel: LanguageIntelligence) -> Dict[str, Any]:
        warnings: List[str] = []
        for idx, entry in enumerate(lang_intel.languages, start=1):
            if not entry.language_name:
                warnings.append(f"Language Entry #{idx} missing name")

        return {
            "is_valid": len(warnings) == 0,
            "language_count": len(lang_intel.languages),
            "warnings": warnings,
        }

class LanguageExtractor:
    """Master Orchestrator for Language Intelligence Engine."""

    def __init__(self) -> None:
        self.candidate_builder = LanguageCandidateBuilder()
        self.normalizer = LanguageNormalizer()
        self.validator = LanguageValidator()

        lang_dict = self._load_json("language_dictionary.json")
        prof_dict = self._load_json("language_proficiency_levels.json")

        self.lang_dict = lang_dict
        self.proficiency_classifier = LanguageProficiencyClassifier(prof_dict)

    def _load_json(self, filename: str) -> Any:
        try:
            path = os.path.join(RESOURCES_DIR, filename)
            if os.path.exists(path):
                with open(path, "r", encoding="utf-8") as f:
                    return json.load(f)
        except Exception as e:
            logger.warning(f"Failed to load resource {filename}: {str(e)}")
        return {}

    def extract(self, layout_doc: LayoutDocument, sections: List[ResumeSection]) -> LanguageIntelligence:
        logger.info(f"LanguageExtractor processing languages for: {layout_doc.file_path}")

        lang_sec_ids = [s.section_id for s in sections if s.section_type == "LANGUAGES"]
        target_blocks: List[TextBlock] = []

        for page in layout_doc.pages:
            for b in page.blocks:
                if any(b.block_id in s.block_ids for s in sections if s.section_id in lang_sec_ids):
                    target_blocks.append(b)

        # Fallback to search full layout if no explicit LANGUAGES section block
        full_text = " ".join([b.text for page in layout_doc.pages for b in page.blocks])

        entries: List[LanguageEntry] = []
        seen_langs = set()
        count = 1

        for canon_lang, aliases in self.lang_dict.items():
            pat = r"\b(?:" + "|".join([re.escape(a) for a in aliases]) + r")\b"
            match = re.search(pat, full_text, re.IGNORECASE)
            if match and canon_lang not in seen_langs:
                # Find context line
                matched_str = match.group(0)
                snippet_start = max(0, match.start() - 30)
                snippet_end = min(len(full_text), match.end() + 30)
                context = full_text[snippet_start:snippet_end]

                prof, is_nat = self.proficiency_classifier.classify_proficiency(context)

                meta = ExtractionMetadata(confidence=0.95, source="dictionary", extractor="LanguageExtractor")
                l_entity = BaseExtractedEntity(
                    entity_id=f"lang_name_{count:03d}",
                    value=canon_lang,
                    raw=matched_str,
                    normalized_value=canon_lang,
                    metadata=meta,
                )

                entry = LanguageEntry(
                    language_id=f"lang_entry_{count:03d}",
                    language_name=l_entity,
                    reading_proficiency=prof,
                    writing_proficiency=prof,
                    speaking_proficiency=prof,
                    overall_proficiency=prof,
                    is_native=is_nat,
                    confidence=0.95,
                )
                entries.append(entry)
                seen_langs.add(canon_lang)
                count += 1

        # Profile Metrics
        known = [e.language_name.value for e in entries if e.language_name]
        natives = [e.language_name.value for e in entries if e.is_native and e.language_name]
        profs = [e.language_name.value for e in entries if e.overall_proficiency in ("Fluent", "Professional", "Native") and e.language_name]
        primary = natives[0] if natives else (known[0] if known else None)

        profile = LanguageProfile(
            languages_known=known,
            native_languages=natives,
            professional_languages=profs,
            multilingual=len(known) > 1,
            primary_language=primary,
        )

        avg_conf = (sum(e.confidence for e in entries) / len(entries)) if entries else 1.0

        return LanguageIntelligence(
            languages=entries,
            language_profile=profile,
            overall_confidence=round(avg_conf, 2),
        )
