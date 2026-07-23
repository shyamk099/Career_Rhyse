"""
Certification Candidate Builder Component for Phase 5.6.
Splits CERTIFICATIONS section blocks into CertificationCandidate boundaries.
"""

import re
from typing import List
from ...models.layout import TextBlock
from ...models.certification import CertificationCandidate
from ...utils.logger import setup_logger

logger = setup_logger("RPI.CertificationCandidateBuilder")

CERT_BOUNDARY_REGEX = r"(?i)\b(certified|certification|certificate|credential|license|badge)\b"

class CertificationCandidateBuilder:
    """Splits certification section blocks into isolated CertificationCandidate objects."""

    def split_into_candidates(self, blocks: List[TextBlock], section_type: str) -> List[CertificationCandidate]:
        if not blocks:
            return []

        candidates: List[CertificationCandidate] = []
        current_blocks: List[TextBlock] = []
        cand_counter = 1

        for block in blocks:
            b_text = block.text.strip()
            is_bold = getattr(block, "is_bold", False) or getattr(block, "font_weight", "").lower() in ("bold", "700")
            is_new_title = (b_text.lower().startswith("aws") or b_text.lower().startswith("databricks") or b_text.lower().startswith("microsoft") or b_text.lower().startswith("google")) or (is_bold and len(b_text.splitlines()) <= 2)
            if current_blocks and is_new_title and any("certified" in b.text.lower() or "issued" in b.text.lower() for b in current_blocks):
                cand = self._create_candidate(current_blocks, section_type, cand_counter)
                if len(cand.raw_text.strip()) > 10 and any(c.isalpha() for c in cand.raw_text):
                    candidates.append(cand)
                    cand_counter += 1
                current_blocks = [block]
            else:
                current_blocks.append(block)

        if current_blocks:
            cand = self._create_candidate(current_blocks, section_type, cand_counter)
            if len(cand.raw_text.strip()) > 10 and any(c.isalpha() for c in cand.raw_text):
                candidates.append(cand)

        logger.info(f"CertificationCandidateBuilder divided {section_type} into {len(candidates)} CertificationCandidate boundaries")
        return candidates

    def _create_candidate(self, blocks: List[TextBlock], section_type: str, idx: int) -> CertificationCandidate:
        raw_text = "\n".join(b.text for b in blocks)
        page_nums = list({b.page_number for b in blocks})
        return CertificationCandidate(
            candidate_id=f"cert_candidate_{idx:03d}",
            section=section_type,
            start_block_id=blocks[0].block_id,
            end_block_id=blocks[-1].block_id,
            page_numbers=page_nums,
            raw_text=raw_text,
            confidence=0.95 if re.search(CERT_BOUNDARY_REGEX, raw_text) else 0.80,
        )
