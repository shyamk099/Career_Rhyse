"""
Refactored Name Extractor with Visual Line Reconstruction & Deterministic IDs.
"""

import re
from typing import List, Dict, Any, Optional
from ...models.layout import TextBlock
from ...models.extraction import BaseExtractedEntity, ExtractionMetadata

EXCLUDE_TITLE_WORDS = {
    "resume", "curriculum", "vitae", "cv", "contact", "information", "summary",
    "skills", "education", "experience", "projects", "profile", "about", "me"
}

class NameExtractor:
    """Reconstructs visual lines to extract candidate full name with deterministic IDs."""

    def extract_name(self, blocks: List[TextBlock]) -> Optional[BaseExtractedEntity]:
        # Step 1: Reconstruct visual lines across top blocks
        lines_candidates: List[Dict[str, Any]] = []

        for block in blocks:
            text_clean = block.text.strip()
            lines = [l.strip() for l in text_clean.splitlines() if l.strip()]

            for line in lines:
                if "@" in line or "http" in line or "www." in line or any(c.isdigit() for c in line if c in "0123456789"):
                    continue

                words = line.split()
                if not (1 <= len(words) <= 5):
                    continue

                if not all(re.match(r"^[a-zA-Z\.\'-]+$", w) for w in words):
                    continue

                lower_line = line.lower()
                if any(w in EXCLUDE_TITLE_WORDS for w in lower_line.split()):
                    continue

                score = 0.0
                matched_rules = []

                if block.bounding_box.y0 <= 150.0:
                    score += 0.35
                    matched_rules.append("Top Page Positioning")

                if block.font_statistics.max_font_size > 12.0:
                    score += 0.25
                    matched_rules.append(f"Prominent Font Size {block.font_statistics.max_font_size}")

                if len(words) in (2, 3, 4):
                    score += 0.30
                    matched_rules.append(f"{len(words)}-word Full Name Structure")
                elif len(words) == 1:
                    score += 0.10
                    matched_rules.append("Single Word Name")

                if line.istitle() or line.isupper():
                    score += 0.15
                    matched_rules.append("Title Case / Upper Case Formatting")

                lines_candidates.append({
                    "name": line,
                    "score": score,
                    "matched_rules": matched_rules,
                })

        if not lines_candidates:
            return None

        best = max(lines_candidates, key=lambda c: c["score"])

        meta = ExtractionMetadata(
            confidence=round(min(0.99, 0.70 + best["score"] / 2.0), 2),
            source="scoring_engine",
            extractor="NameExtractor",
            rule=", ".join(best["matched_rules"]),
            matched_pattern="Line Reconstruction Engine",
            normalized=True,
            validated=True,
        )

        return BaseExtractedEntity(
            entity_id="contact_name_001",
            value=best["name"],
            raw=best["name"],
            normalized_value=best["name"],
            metadata=meta,
        )
