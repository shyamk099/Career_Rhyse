"""
Award Candidate Builder Component for Phase 5.7.
Splits AWARDS, HONORS, and ACHIEVEMENTS section blocks into AwardCandidate boundaries.
"""

import re
from typing import List
from ...models.layout import TextBlock
from ...models.awards import AwardCandidate
from ...utils.logger import setup_logger

logger = setup_logger("RPI.AwardCandidateBuilder")

AWARD_BOUNDARY_REGEX = r"(?i)\b(award|honor|scholarship|achievement|gold medalist|dean's list|hackathon winner|best performer|patent)\b"

class AwardCandidateBuilder:
    """Splits award section blocks into isolated AwardCandidate objects."""

    def split_into_candidates(self, blocks: List[TextBlock], section_type: str) -> List[AwardCandidate]:
        if not blocks:
            return []

        candidates: List[AwardCandidate] = []
        current_blocks: List[TextBlock] = []
        cand_counter = 1

        for block in blocks:
            b_text = block.text.strip()
            is_bold = getattr(block, "is_bold", False) or getattr(block, "font_weight", "").lower() in ("bold", "700")
            is_new_award = (re.search(AWARD_BOUNDARY_REGEX, b_text) or is_bold) and not (b_text.lower().startswith("issued") or b_text.lower().startswith("organization"))
            if current_blocks and is_new_award and any(len(b.text.strip()) > 8 for b in current_blocks):
                cand = self._create_candidate(current_blocks, section_type, cand_counter)
                if len(cand.raw_text.strip()) > 8 and any(c.isalpha() for c in cand.raw_text):
                    candidates.append(cand)
                    cand_counter += 1
                current_blocks = [block]
            else:
                current_blocks.append(block)

        if current_blocks:
            cand = self._create_candidate(current_blocks, section_type, cand_counter)
            if len(cand.raw_text.strip()) > 8 and any(c.isalpha() for c in cand.raw_text):
                candidates.append(cand)

        logger.info(f"AwardCandidateBuilder divided {section_type} into {len(candidates)} AwardCandidate boundaries")
        return candidates

    def _create_candidate(self, blocks: List[TextBlock], section_type: str, idx: int) -> AwardCandidate:
        raw_text = "\n".join(b.text for b in blocks)
        page_nums = list({b.page_number for b in blocks})
        return AwardCandidate(
            candidate_id=f"award_candidate_{idx:03d}",
            section=section_type,
            start_block_id=blocks[0].block_id,
            end_block_id=blocks[-1].block_id,
            page_numbers=page_nums,
            raw_text=raw_text,
            confidence=0.95 if re.search(AWARD_BOUNDARY_REGEX, raw_text) else 0.80,
        )
