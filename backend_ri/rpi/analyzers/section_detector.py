"""
Refactored SectionDetector Component for Phase 4 Final Production Polish.
Focuses strictly on structural boundaries, explainability, multi-page continuation, structural statistics, geometry, and reading order metadata.
"""

import os
import json
import time
import re
from typing import List, Dict, Any, Optional, Tuple
from ..interfaces.analyzer import IAnalyzer
from ..models.layout import LayoutDocument, TextBlock, PageLayout, BoundingBox
from ..models.section import (
    ResumeSection,
    SectionScore,
    SectionExplanation,
    SectionStatistics,
    ReadingOrderMetadata,
    SectionOrderMetadata,
    DetectionMetadata,
)
from .section_scorer import SectionScorer
from .section_validator import SectionValidator
from ..config import config
from ..utils.logger import setup_logger

logger = setup_logger("RPI.SectionDetector")

OUTPUT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "output", "rpi"))

class SectionDetector(IAnalyzer):
    """
    Finalized Phase 4 Intelligent Section Detection Engine.
    Executes sub-pipeline: Heading Candidates -> Section Candidates -> Section Scorer -> Section Validator -> Resume Sections.
    """

    def __init__(self) -> None:
        self.scorer = SectionScorer()
        self.validator = SectionValidator()

    def analyze(self, layout_doc: LayoutDocument) -> List[ResumeSection]:
        """Analyzes LayoutDocument and returns detected list of ResumeSection objects."""
        logger.info(f"Phase 4 Intelligent Section Detection Started for: {layout_doc.file_path}")
        start_time = time.perf_counter()

        heading_candidates = self._extract_heading_candidates(layout_doc)
        section_candidates, scores_map, exp_map = self._build_section_candidates(layout_doc, heading_candidates)
        detected_sections = self._assemble_sections(layout_doc, section_candidates, scores_map, exp_map)

        # Update Section Order Metadata (index, previous_section, next_section)
        for idx, sec in enumerate(detected_sections):
            prev_type = detected_sections[idx - 1].section_type if idx > 0 else None
            next_type = detected_sections[idx + 1].section_type if idx < len(detected_sections) - 1 else None
            sec.section_order_metadata = SectionOrderMetadata(
                section_index=idx,
                previous_section=prev_type,
                next_section=next_type,
            )

        total_blocks = sum(len(p.blocks) for p in layout_doc.pages)
        validation_results = self.validator.validate_sections(detected_sections, total_blocks)

        elapsed_ms = (time.perf_counter() - start_time) * 1000
        logger.info(f"Phase 4 Section Detection Completed | Sections Detected: {len(detected_sections)} | Time: {elapsed_ms:.2f} ms")

        # Export self-contained phase_04.json
        self._export_phase_04_json(layout_doc, detected_sections, heading_candidates, section_candidates, scores_map, validation_results, elapsed_ms)

        return detected_sections

    def _extract_heading_candidates(self, layout_doc: LayoutDocument) -> List[Dict[str, Any]]:
        candidates = []
        for page in layout_doc.pages:
            for b in page.blocks:
                if b.is_heading_candidate or b.block_type == "HEADING":
                    candidates.append({
                        "block_id": b.block_id,
                        "page_number": page.page_number,
                        "text": b.text,
                        "heading_score": b.heading_score,
                    })
        return candidates

    def _build_section_candidates(
        self, layout_doc: LayoutDocument, candidates: List[Dict[str, Any]]
    ) -> Tuple[List[Dict[str, Any]], Dict[str, SectionScore], Dict[str, SectionExplanation]]:
        section_candidates = []
        scores_map = {}
        exp_map = {}

        for page in layout_doc.pages:
            for b in page.blocks:
                if any(c["block_id"] == b.block_id for c in candidates):
                    c_type, score_obj, exp_obj = self.scorer.score_block(b, page)
                    scores_map[b.block_id] = score_obj
                    exp_map[b.block_id] = exp_obj
                    if c_type != "UNKNOWN" and score_obj.confidence >= 0.40:
                        section_candidates.append({
                            "block_id": b.block_id,
                            "page_number": page.page_number,
                            "canonical_type": c_type,
                            "title": b.text.strip(),
                            "confidence": score_obj.confidence,
                        })

        return section_candidates, scores_map, exp_map

    def _assemble_sections(
        self,
        layout_doc: LayoutDocument,
        candidates: List[Dict[str, Any]],
        scores_map: Dict[str, SectionScore],
        exp_map: Dict[str, SectionExplanation]
    ) -> List[ResumeSection]:
        sections: List[ResumeSection] = []
        section_counter = 0

        # Collect all blocks across ALL pages in reading order sequence
        all_blocks: List[TextBlock] = []
        for page in layout_doc.pages:
            sorted_p_blocks = sorted(page.blocks, key=lambda b: b.reading_order_index)
            all_blocks.extend(sorted_p_blocks)

        current_section: Optional[ResumeSection] = None

        for global_idx, block in enumerate(all_blocks):
            cand_info = next((c for c in candidates if c["block_id"] == block.block_id), None)

            if cand_info:
                if current_section:
                    self._finalize_section_boundaries_and_stats(current_section, all_blocks)
                    sections.append(current_section)

                score_obj = scores_map.get(block.block_id, SectionScore(score=0.90, confidence=0.90))
                exp_obj = exp_map.get(block.block_id, SectionExplanation(summary="Section candidate heading match"))
                c_type = cand_info["canonical_type"]

                slug = re.sub(r'[^a-zA-Z0-9]', '_', cand_info['title'].lower())[:15]
                sec_id = f"sec_p{block.page_number}_{slug}_{section_counter}"

                current_section = ResumeSection(
                    section_id=sec_id,
                    parent_section_id=None,
                    child_sections=[],
                    section_type=c_type,
                    title=cand_info["title"],
                    heading_block_id=block.block_id,
                    start_block_id=block.block_id,
                    end_block_id=block.block_id,
                    block_ids=[block.block_id],
                    paragraph_ids=[p.paragraph_id for p in block.paragraphs],
                    line_ids=[l.line_id for l in block.lines],
                    bounding_box=block.bounding_box,
                    page_numbers=[block.page_number],
                    start_page=block.page_number,
                    end_page=block.page_number,
                    column_ids=[block.column_id],
                    reading_order_start=block.reading_order_index,
                    reading_order_end=block.reading_order_index,
                    confidence=score_obj.confidence,
                    explanation=exp_obj,
                    detection_metadata=DetectionMetadata(
                        detected_by="HeadingDictionary",
                        dictionary_alias=cand_info["title"],
                        canonical_type=c_type,
                        detected_at="Phase4",
                    ),
                    detection_reason=score_obj.detection_reasons,
                )
                section_counter += 1
            else:
                if current_section:
                    current_section.block_ids.append(block.block_id)
                    current_section.paragraph_ids.extend([p.paragraph_id for p in block.paragraphs])
                    current_section.line_ids.extend([l.line_id for l in block.lines])
                    current_section.end_block_id = block.block_id
                    current_section.reading_order_end = block.reading_order_index
                    if block.page_number not in current_section.page_numbers:
                        current_section.page_numbers.append(block.page_number)
                        current_section.end_page = block.page_number
                    if block.column_id not in current_section.column_ids:
                        current_section.column_ids.append(block.column_id)
                else:
                    has_contact = self.scorer.inspect_header_for_contact(block.text)
                    sec_type = "CONTACT" if has_contact else "HEADER"
                    title = "Contact Information" if has_contact else "Header Information"
                    reasons = ["Header Contact Information Detected"] if has_contact else ["Header Information Before First Section"]

                    sec_id = f"sec_p{block.page_number}_{sec_type.lower()}_{section_counter}"
                    exp_obj = SectionExplanation(
                        summary=f"Header content classified as {sec_type}.",
                        reasons=reasons,
                        confidence_breakdown={"contact_pattern": 0.95} if has_contact else {"header_intro": 0.85},
                    )

                    current_section = ResumeSection(
                        section_id=sec_id,
                        parent_section_id=None,
                        child_sections=[],
                        section_type=sec_type,
                        title=title,
                        heading_block_id=None,
                        start_block_id=block.block_id,
                        end_block_id=block.block_id,
                        block_ids=[block.block_id],
                        paragraph_ids=[p.paragraph_id for p in block.paragraphs],
                        line_ids=[l.line_id for l in block.lines],
                        bounding_box=block.bounding_box,
                        page_numbers=[block.page_number],
                        start_page=block.page_number,
                        end_page=block.page_number,
                        column_ids=[block.column_id],
                        reading_order_start=block.reading_order_index,
                        reading_order_end=block.reading_order_index,
                        confidence=0.95 if has_contact else 0.85,
                        explanation=exp_obj,
                        detection_metadata=DetectionMetadata(
                            detected_by="HeaderPatternInspector",
                            dictionary_alias=title,
                            canonical_type=sec_type,
                            detected_at="Phase4",
                        ),
                        detection_reason=reasons,
                    )
                    section_counter += 1

        if current_section:
            self._finalize_section_boundaries_and_stats(current_section, all_blocks)
            sections.append(current_section)

        return sections

    def _finalize_section_boundaries_and_stats(self, section: ResumeSection, all_blocks: List[TextBlock]) -> None:
        sec_blocks = [b for b in all_blocks if b.block_id in section.block_ids and b.bounding_box.width > 0]
        if sec_blocks:
            x0 = min(b.bounding_box.x0 for b in sec_blocks)
            y0 = min(b.bounding_box.y0 for b in sec_blocks)
            x1 = max(b.bounding_box.x1 for b in sec_blocks)
            y1 = max(b.bounding_box.y1 for b in sec_blocks)
            section.bounding_box = BoundingBox(
                x0=x0, y0=y0, x1=x1, y1=y1,
                width=x1 - x0, height=y1 - y0,
                center_x=(x0 + x1) / 2.0, center_y=(y0 + y1) / 2.0,
            )

        # Pure Structural Statistics Computation
        total_p = sum(len(b.paragraphs) for b in sec_blocks)
        total_l = sum(len(b.lines) for b in sec_blocks)
        total_w = sum(b.word_count for b in sec_blocks)
        total_c = sum(len(b.text) for b in sec_blocks)

        sizes = [b.font_statistics.avg_font_size for b in sec_blocks if b.font_statistics.avg_font_size > 0]
        avg_font = round(sum(sizes) / len(sizes), 2) if sizes else 10.0

        section.statistics = SectionStatistics(
            block_count=len(sec_blocks),
            paragraph_count=total_p,
            line_count=total_l,
            word_count=total_w,
            character_count=total_c,
            average_font_size=avg_font,
            average_line_spacing=1.2,
        )

        section.reading_order_metadata = ReadingOrderMetadata(
            start_reading_order=section.reading_order_start,
            end_reading_order=section.reading_order_end,
        )

    def _export_phase_04_json(
        self,
        layout_doc: LayoutDocument,
        sections: List[ResumeSection],
        heading_candidates: List[Dict[str, Any]],
        section_candidates: List[Dict[str, Any]],
        scores_map: Dict[str, SectionScore],
        validation_results: Dict[str, Any],
        elapsed_ms: float,
    ) -> None:
        try:
            phases_dir = os.path.join(OUTPUT_DIR, "phases")
            os.makedirs(phases_dir, exist_ok=True)
            sec_dicts = [s.to_dict() for s in sections]

            statistics = {
                "total_sections": len(sections),
                "known_sections": sum(1 for s in sections if s.section_type not in ("UNKNOWN", "HEADER")),
                "unknown_sections": sum(1 for s in sections if s.section_type == "UNKNOWN"),
                "average_confidence": round(sum(s.confidence for s in sections) / max(1, len(sections)), 2),
                "average_heading_score": round(sum(c["heading_score"] for c in heading_candidates) / max(1, len(heading_candidates)), 2) if heading_candidates else 0.0,
                "average_section_size": round(sum(len(s.block_ids) for s in sections) / max(1, len(sections)), 1),
                "largest_section": max(sections, key=lambda s: len(s.block_ids)).section_type if sections else None,
            }

            phase_04_content = {
                "metadata": {
                    "file_path": layout_doc.file_path,
                    "file_type": layout_doc.file_type,
                    "page_count": layout_doc.page_count,
                    "processing_time_ms": round(elapsed_ms, 2),
                },
                "statistics": statistics,
                "validation": validation_results,
                "heading_candidates": heading_candidates,
                "section_candidates": section_candidates,
                "sections": sec_dicts,
            }

            with open(os.path.join(phases_dir, "phase_04.json"), "w", encoding="utf-8") as f:
                json.dump(phase_04_content, f, indent=2, ensure_ascii=False)

            if getattr(config, "debug_output", False):
                debug_dir = os.path.join(OUTPUT_DIR, "debug")
                os.makedirs(debug_dir, exist_ok=True)
                with open(os.path.join(debug_dir, "phase_04_debug.json"), "w", encoding="utf-8") as f:
                    json.dump(phase_04_content, f, indent=2, ensure_ascii=False)

            logger.info("Successfully exported phases/phase_04.json conforming strictly to structural responsibilities")
        except Exception as e:
            logger.warning(f"Failed to export phase_04.json: {str(e)}")
