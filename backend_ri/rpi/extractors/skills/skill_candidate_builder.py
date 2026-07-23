"""
Skill Candidate Builder Component for Phase 5.4.
Scans SKILLS, EXPERIENCE, PROJECTS, CERTIFICATIONS, and SUMMARY sections to extract candidates.
"""

import re
from typing import List, Dict, Any
from ...models.layout import LayoutDocument, TextBlock
from ...models.section import ResumeSection
from ...models.skills import SkillCandidate
from ...utils.logger import setup_logger

logger = setup_logger("RPI.SkillCandidateBuilder")

DELIMITERS_REGEX = r"[,|•·\n;\t\/]"

class SkillCandidateBuilder:
    """Extracts raw candidate skills across all resume sections."""

    def build_candidates(self, layout_doc: LayoutDocument, sections: List[ResumeSection]) -> List[SkillCandidate]:
        candidates: List[SkillCandidate] = []
        cand_counter = 1

        sec_map: Dict[str, str] = {}
        for s in sections:
            for b_id in s.block_ids:
                sec_map[b_id] = s.section_type

        for page in layout_doc.pages:
            for b in page.blocks:
                sec_type = sec_map.get(b.block_id, "GENERAL")
                b_text = b.text.strip()
                if not b_text:
                    continue

                if sec_type in ("SKILLS", "TECHNICAL_SKILLS"):
                    tokens = [t.strip() for t in re.split(DELIMITERS_REGEX, b_text) if len(t.strip()) > 1]
                    for tok in tokens:
                        # Clean leading category labels e.g. "Languages: Python, Java"
                        clean_tok = re.sub(r"^(?:languages|frameworks|tools|databases|cloud|skills)[:\s]*", "", tok, flags=re.IGNORECASE).strip()
                        if clean_tok and not clean_tok.lower().startswith("skills"):
                            candidates.append(SkillCandidate(
                                candidate_id=f"skill_cand_{cand_counter:03d}",
                                raw_value=clean_tok,
                                section="Skills",
                                source_text=b_text,
                                confidence=0.95
                            ))
                            cand_counter += 1
                else:
                    # In experience/summary/projects, candidate builder passes text snippets for dictionary matching
                    candidates.append(SkillCandidate(
                        candidate_id=f"skill_cand_{cand_counter:03d}",
                        raw_value=b_text,
                        section=sec_type.title(),
                        source_text=b_text,
                        confidence=0.85
                    ))
                    cand_counter += 1

        logger.info(f"SkillCandidateBuilder generated {len(candidates)} raw skill candidates across sections")
        return candidates
