"""
Education Entry Splitter Component for Phase 5.3.
"""

import re
from typing import List
from ...models.layout import TextBlock
from ...models.education import EducationCandidate
from ...utils.logger import setup_logger

logger = setup_logger("RPI.EducationEntrySplitter")

EDU_DEGREE_REGEX = r"(?i)\b(b\.?tech|b\.?e\.?|b\.?sc|bca|b\.?com|ba|mba|m\.?tech|mca|m\.?sc|ms|me|phd|diploma|intermediate|ssc|hsc|10th|12th)\b"
EDU_DATE_REGEX = r"\b(20\d{2}|19\d{2})\b"

class EducationEntrySplitter:
    """Splits EDUCATION section blocks into isolated EducationCandidate objects."""

    def split_into_candidates(self, blocks: List[TextBlock]) -> List[EducationCandidate]:
        if not blocks:
            return []

        candidates: List[EducationCandidate] = []
        current_blocks: List[TextBlock] = []
        cand_counter = 1

        for block in blocks:
            b_text = block.text.strip()
            # Split candidate if block contains degree or date pattern and current_blocks already has content
            has_deg = bool(re.search(EDU_DEGREE_REGEX, b_text))
            has_date = bool(re.search(EDU_DATE_REGEX, b_text))
            if current_blocks and (has_deg or has_date) and (any(re.search(EDU_DEGREE_REGEX, b.text) for b in current_blocks) or any(re.search(EDU_DATE_REGEX, b.text) for b in current_blocks)):
                cand = self._create_candidate(current_blocks, cand_counter)
                if len(cand.raw_text.strip()) > 10 and any(c.isalpha() for c in cand.raw_text):
                    candidates.append(cand)
                    cand_counter += 1
                current_blocks = [block]
            else:
                current_blocks.append(block)

        if current_blocks:
            cand = self._create_candidate(current_blocks, cand_counter)
            if len(cand.raw_text.strip()) > 10 and any(c.isalpha() for c in cand.raw_text):
                candidates.append(cand)

        logger.info(f"EducationEntrySplitter divided section into {len(candidates)} EducationCandidate boundaries")
        return candidates

    def _create_candidate(self, blocks: List[TextBlock], idx: int) -> EducationCandidate:
        raw_text = "\n".join(b.text for b in blocks)
        page_nums = list({b.page_number for b in blocks})
        return EducationCandidate(
            candidate_id=f"edu_candidate_{idx:03d}",
            start_block_id=blocks[0].block_id,
            end_block_id=blocks[-1].block_id,
            page_numbers=page_nums,
            raw_text=raw_text,
            confidence=0.95 if re.search(EDU_DEGREE_REGEX, raw_text) else 0.70,
        )
