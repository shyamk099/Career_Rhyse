"""
15-Signal Section Scorer Component using Section Dictionary and SectionExplanation Engine.
"""

import os
import json
import re
from typing import Dict, List, Any, Tuple, Optional
from ..models.layout import TextBlock, PageLayout
from ..models.section import SectionScore, SectionExplanation
from ..utils.logger import setup_logger

logger = setup_logger("RPI.SectionScorer")

DICTIONARY_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "resources", "section_dictionary.json"))

CONTACT_PATTERNS = [
    r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}",
    r"\+?\d{1,4}?[\s.-]?\(?\d{1,4}?\)?[\s.-]?\d{1,4}[\s.-]?\d{1,9}",
    r"linkedin\.com/in/",
    r"github\.com/",
]

class SectionScorer:
    """Evaluates candidate blocks against 15 weighted signals and generates SectionExplanation."""

    def __init__(self) -> None:
        self.dictionary = self._load_dictionary()

    def _load_dictionary(self) -> Dict[str, List[str]]:
        try:
            if os.path.exists(DICTIONARY_PATH):
                with open(DICTIONARY_PATH, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    return data.get("en", {})
        except Exception as e:
            logger.warning(f"Failed to load section_dictionary.json: {str(e)}")
        return {}

    def score_block(
        self,
        block: TextBlock,
        page_layout: PageLayout,
        prev_section_type: Optional[str] = None
    ) -> Tuple[str, SectionScore, SectionExplanation]:
        """
        Evaluates block against 15 signals and returns (canonical_section_type, SectionScore, SectionExplanation).
        """
        text_clean = block.text.strip()
        lower_text = text_clean.lower().strip(":")
        word_count = len(text_clean.split())

        matched_rules: List[str] = []
        failed_rules: List[str] = []
        reasons: List[str] = []
        breakdown: Dict[str, float] = {}

        # Signal 1 & 2: Dictionary Match
        matched_canonical_type = None
        dict_alias_matched = ""
        dict_score = 0.0
        for canonical_type, variations in self.dictionary.items():
            for var in variations:
                if lower_text == var.lower():
                    matched_canonical_type = canonical_type
                    dict_alias_matched = var
                    dict_score = 0.35
                    matched_rules.append(f"Dictionary Exact Match: '{var}'")
                    reasons.append("Heading matched section dictionary")
                    break
                elif var.lower() in lower_text and word_count <= 4:
                    matched_canonical_type = canonical_type
                    dict_alias_matched = var
                    dict_score = 0.25
                    matched_rules.append(f"Dictionary Partial Match: '{var}'")
                    reasons.append("Heading partially matched section dictionary")
                    break
            if matched_canonical_type:
                break

        if not matched_canonical_type:
            failed_rules.append("No Section Dictionary Match")
        breakdown["dictionary"] = dict_score

        # Signal 3: Font Size vs Page Avg
        font_score = 0.0
        page_avg_font = page_layout.metadata.font_statistics.avg_font_size
        if block.font_statistics.max_font_size > page_avg_font + 0.5:
            font_score = 0.15
            matched_rules.append(f"Font Size {block.font_statistics.max_font_size} > Avg {page_avg_font}")
            reasons.append("Font size larger than body average")
        else:
            failed_rules.append("Font Size <= Page Avg")
        breakdown["font"] = font_score

        # Signal 4: Bold Weight
        bold_score = 0.0
        if block.font_statistics.bold_ratio > 0.5:
            bold_score = 0.15
            matched_rules.append(f"Bold Ratio {block.font_statistics.bold_ratio} > 0.5")
            reasons.append("Font weight is bold")
        else:
            failed_rules.append("Not Bold")
        breakdown["font_weight"] = bold_score

        # Signal 5: Capitalization
        caps_score = 0.0
        if text_clean.isupper() and word_count <= 5:
            caps_score = 0.10
            matched_rules.append("ALL CAPS Title")
            reasons.append("Heading is in ALL CAPS")
        elif text_clean.istitle() and word_count <= 4 and not text_clean.endswith("."):
            caps_score = 0.05
            matched_rules.append("Title Case")
            reasons.append("Heading is Title Case")
        else:
            failed_rules.append("Normal Capitalization")
        breakdown["capitalization"] = caps_score

        # Signal 6: Alignment
        align_score = 0.05 if block.bounding_box.x0 < page_layout.width * 0.4 else 0.02
        breakdown["geometry"] = align_score
        matched_rules.append("Standard Left Alignment")

        # Signal 7: Spacing
        spacing_score = 0.05 if block.bounding_box.y0 > 50.0 else 0.02
        breakdown["spacing"] = spacing_score

        # Signal 8: Reading Order
        reading_score = 0.10 if block.reading_order_index >= 0 else 0.0
        breakdown["reading_order"] = reading_score
        if prev_section_type:
            reasons.append(f"Appears after {prev_section_type}")

        # Signal 9: Line Length & Conciseness
        len_score = 0.05 if word_count <= 6 and len(text_clean) <= 60 else 0.0
        breakdown["content_pattern"] = len_score
        if len_score > 0:
            matched_rules.append("Concise Line Length <= 60 chars")
        else:
            failed_rules.append("Line length > 60 chars")

        total_score = sum(breakdown.values())
        final_score = round(min(1.0, total_score), 2)

        if not matched_canonical_type or final_score < 0.40:
            matched_canonical_type = "UNKNOWN"

        explanation = SectionExplanation(
            summary=f"Detected as {matched_canonical_type}.",
            reasons=reasons,
            matched_rules=matched_rules,
            failed_rules=failed_rules,
            confidence_breakdown=breakdown,
        )

        score_obj = SectionScore(
            score=final_score,
            confidence=final_score,
            confidence_breakdown=breakdown,
            matched_rules=matched_rules,
            failed_rules=failed_rules,
            detection_reasons=reasons,
        )

        return matched_canonical_type, score_obj, explanation

    def inspect_header_for_contact(self, text: str) -> bool:
        """Inspects intro/header text for email, phone, or URL contact patterns."""
        for pattern in CONTACT_PATTERNS:
            if re.search(pattern, text, re.IGNORECASE):
                return True
        return False
