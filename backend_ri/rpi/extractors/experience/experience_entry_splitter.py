"""
Experience Entry Splitter Component for Phase 5.2.
Splits raw EXPERIENCE section blocks into isolated ExperienceCandidate boundaries.
"""

import re
from typing import List, Dict, Any
from ...models.layout import TextBlock
from ...models.section import ResumeSection
from ...models.experience import ExperienceCandidate
from ...utils.logger import setup_logger

logger = setup_logger("RPI.ExperienceEntrySplitter")

DATE_RANGE_PATTERN = r"(?i)\b(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?|\d{1,2})[\s/-]+(\d{4})\s*(?:to|-|–|—|\s)\s*(present|current|till date|(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?|\d{1,2})[\s/-]+(\d{4}))\b"

class ExperienceEntrySplitter:
    """Splits EXPERIENCE section blocks into isolated ExperienceCandidate objects based on date ranges and headers."""

    def split_into_candidates(self, blocks: List[TextBlock]) -> List[ExperienceCandidate]:
        if not blocks:
            return []

        candidates: List[ExperienceCandidate] = []
        current_blocks: List[TextBlock] = []
        cand_counter = 1

        for block in blocks:
            b_text = block.text.strip()
            # Split if block contains a new date range pattern and current_blocks already has content
            if current_blocks and re.search(DATE_RANGE_PATTERN, b_text) and any(re.search(DATE_RANGE_PATTERN, b.text) for b in current_blocks):
                cand = self._create_candidate(current_blocks, cand_counter)
                if len(cand.raw_text.strip()) > 15 and any(c.isalpha() for c in cand.raw_text):
                    candidates.append(cand)
                    cand_counter += 1
                current_blocks = [block]
            else:
                current_blocks.append(block)

        if current_blocks:
            cand = self._create_candidate(current_blocks, cand_counter)
            if len(cand.raw_text.strip()) > 15 and any(c.isalpha() for c in cand.raw_text):
                candidates.append(cand)

        valid_cands = [c for c in candidates if len(c.raw_text.strip()) > 15 and any(c.isalpha() for c in c.raw_text)]
        logger.info(f"ExperienceEntrySplitter divided section into {len(valid_cands)} ExperienceCandidate boundaries")
        return valid_cands

    def _create_candidate(self, blocks: List[TextBlock], idx: int) -> ExperienceCandidate:
        raw_text = "\n".join(b.text for b in blocks)
        page_nums = list({b.page_number for b in blocks})
        return ExperienceCandidate(
            candidate_id=f"exp_candidate_{idx:03d}",
            start_block_id=blocks[0].block_id,
            end_block_id=blocks[-1].block_id,
            page_numbers=page_nums,
            raw_text=raw_text,
            confidence=0.95 if re.search(DATE_RANGE_PATTERN, raw_text) else 0.70,
        )
