"""
Layout Analyzer Component conforming to Strict Production Output Policy.
Eliminates standalone JSON files (layout_statistics.json, layout_debug.json, etc.).
All rich metadata, layout data, font statistics, and validation results are embedded directly in phase JSONs.
"""

import os
import json
import time
from typing import List, Dict, Any
from ..interfaces.analyzer import IAnalyzer
from ..models.document import TextDocument
from ..models.layout import LayoutDocument, PageLayout, LayoutMetadata, WhitespaceMetrics
from .block_detector import BlockDetector
from .column_detector import ColumnDetector
from .reading_order import ReadingOrderDetector
from .layout_detector import LayoutDetector
from .layout_validator import LayoutValidator
from ..config import config
from ..utils.logger import setup_logger

logger = setup_logger("RPI.LayoutAnalyzer")

OUTPUT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "output", "rpi"))

class LayoutAnalyzer(IAnalyzer):
    """
    Orchestrates normalized visual layout analysis on TextDocument.
    Conforms to Strict Production Output Policy.
    """

    def __init__(self) -> None:
        self.block_detector = BlockDetector()
        self.column_detector = ColumnDetector()
        self.reading_order_detector = ReadingOrderDetector()
        self.layout_detector = LayoutDetector()
        self.layout_validator = LayoutValidator()

    def analyze(self, text_doc: TextDocument) -> LayoutDocument:
        """Analyzes document visual layout structure into normalized LayoutDocument representation."""
        logger.info(f"Normalized Layout Analysis Started for file: {text_doc.file_path}")
        start_time = time.perf_counter()

        pages_blocks = self.block_detector.detect_blocks(text_doc)

        pages_layout: List[PageLayout] = []
        global_heading_candidates: List[str] = []
        global_heading_candidate_objs: List[Dict[str, Any]] = []

        total_lines_count = 0
        total_words_count = 0
        total_paragraphs_count = 0
        total_blocks_count = 0

        for page_idx, blocks in enumerate(pages_blocks):
            page_num = page_idx + 1

            p_width = text_doc.pages[page_idx].width if page_idx < len(text_doc.pages) else 612.0
            p_height = text_doc.pages[page_idx].height if page_idx < len(text_doc.pages) else 792.0

            col_count, col_bounds, col_widths, col_conf = self.column_detector.detect_columns(blocks, page_width=p_width)
            reading_order = self.reading_order_detector.determine_reading_order(blocks, col_count)

            page_layout = self.layout_detector.analyze_page_geometry(blocks, page_num, text_doc.file_type, page_width=p_width, page_height=p_height)
            page_layout.reading_order = reading_order
            page_layout.block_ids = [b.block_id for b in blocks]
            page_layout.metadata.column_count = col_count
            page_layout.metadata.column_boundaries = col_bounds
            page_layout.metadata.column_widths = col_widths
            page_layout.metadata.column_confidence = col_conf

            pages_layout.append(page_layout)

            total_blocks_count += len(blocks)
            total_paragraphs_count += sum(len(b.paragraphs) for b in blocks)
            total_lines_count += sum(len(b.lines) for b in blocks)
            total_words_count += sum(b.word_count for b in blocks)

            for cand_obj in page_layout.metadata.heading_candidates:
                global_heading_candidate_objs.append(cand_obj)
                if cand_obj["text"] not in global_heading_candidates:
                    global_heading_candidates.append(cand_obj["text"])

        all_words = [w for p in pages_layout for w in p.words]
        global_font_stats = self.layout_detector._compute_page_font_statistics(all_words)

        global_meta = LayoutMetadata(
            column_count=max((p.metadata.column_count for p in pages_layout), default=1),
            column_boundaries=pages_layout[0].metadata.column_boundaries if pages_layout else [],
            column_widths=pages_layout[0].metadata.column_widths if pages_layout else [],
            column_confidence=pages_layout[0].metadata.column_confidence if pages_layout else 1.0,
            font_statistics=global_font_stats,
            whitespace=pages_layout[0].metadata.whitespace if pages_layout else WhitespaceMetrics(),
            headers=[h for p in pages_layout for h in p.metadata.headers],
            footers=[f for p in pages_layout for f in p.metadata.footers],
            heading_candidates=global_heading_candidate_objs,
        )

        layout_doc = LayoutDocument(
            file_path=text_doc.file_path,
            file_type=text_doc.file_type,
            page_count=len(pages_layout),
            pages=pages_layout,
            metadata=global_meta,
            global_metadata=global_meta,
            heading_candidates=global_heading_candidates,
        )

        validation_results = self.layout_validator.validate(layout_doc)

        elapsed_ms = (time.perf_counter() - start_time) * 1000
        logger.info(f"Production Layout Analysis Completed | Pages: {layout_doc.page_count} | Blocks: {total_blocks_count} | Time: {elapsed_ms:.2f} ms")

        # Save debug artifact ONLY if config.debug_output is True
        if getattr(config, "debug_output", False):
            self._export_debug_file(layout_doc)

        return layout_doc

    def _export_debug_file(self, layout_doc: LayoutDocument) -> None:
        try:
            debug_dir = os.path.join(OUTPUT_DIR, "debug")
            os.makedirs(debug_dir, exist_ok=True)
            with open(os.path.join(debug_dir, "phase_03_debug.json"), "w", encoding="utf-8") as f:
                json.dump(layout_doc.to_dict(), f, indent=2, ensure_ascii=False)
        except Exception as e:
            logger.warning(f"Failed to export debug file: {str(e)}")
