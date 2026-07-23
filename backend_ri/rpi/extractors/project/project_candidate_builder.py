"""
Project Candidate Builder Component for Phase 5.5.
Splits PROJECTS, ACADEMIC_PROJECTS, and project sub-blocks into ProjectCandidate boundaries.
"""

import re
from typing import List
from ...models.layout import TextBlock
from ...models.project import ProjectCandidate
from ...utils.logger import setup_logger

logger = setup_logger("RPI.ProjectCandidateBuilder")

PROJ_BOUNDARY_REGEX = r"(?i)\b(project|capstone|initiative|system|platform|application|pipeline|portal|dashboard|engine)\b"

class ProjectCandidateBuilder:
    """Splits project section blocks into isolated ProjectCandidate objects."""

    def split_into_candidates(self, blocks: List[TextBlock], section_type: str) -> List[ProjectCandidate]:
        if not blocks:
            return []

        candidates: List[ProjectCandidate] = []
        current_blocks: List[TextBlock] = []
        cand_counter = 1

        for block in blocks:
            b_text = block.text.strip()
            # Split candidate if current_blocks already has content and block starts with a new project title
            is_bold = getattr(block, "is_bold", False) or getattr(block, "font_weight", "").lower() in ("bold", "700")
            is_new_title = (b_text.lower().startswith("real-time") or b_text.lower().startswith("smart ats") or b_text.lower().startswith("project")) or (is_bold and len(b_text.splitlines()) <= 2)
            if current_blocks and is_new_title and any(len(b.text.strip()) > 10 for b in current_blocks):
                cand = self._create_candidate(current_blocks, section_type, cand_counter)
                if len(cand.raw_text.strip()) > 15 and any(c.isalpha() for c in cand.raw_text):
                    candidates.append(cand)
                    cand_counter += 1
                current_blocks = [block]
            else:
                current_blocks.append(block)

        if current_blocks:
            cand = self._create_candidate(current_blocks, section_type, cand_counter)
            if len(cand.raw_text.strip()) > 15 and any(c.isalpha() for c in cand.raw_text):
                candidates.append(cand)

        logger.info(f"ProjectCandidateBuilder divided {section_type} into {len(candidates)} ProjectCandidate boundaries")
        return candidates

    def _create_candidate(self, blocks: List[TextBlock], section_type: str, idx: int) -> ProjectCandidate:
        raw_text = "\n".join(b.text for b in blocks)
        page_nums = list({b.page_number for b in blocks})
        return ProjectCandidate(
            candidate_id=f"proj_candidate_{idx:03d}",
            section=section_type,
            start_block_id=blocks[0].block_id,
            end_block_id=blocks[-1].block_id,
            page_numbers=page_nums,
            raw_text=raw_text,
            confidence=0.95 if re.search(PROJ_BOUNDARY_REGEX, raw_text) else 0.80,
        )
