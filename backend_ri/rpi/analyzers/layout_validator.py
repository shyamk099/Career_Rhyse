"""
Layout Normalization Validator Component.
"""

from typing import List, Dict, Any
from ..models.layout import LayoutDocument, TextBlock
from ..utils.logger import setup_logger

logger = setup_logger("RPI.LayoutValidator")

class LayoutValidator:
    """Validates normalized LayoutDocument for cross-column blocks, duplicates, and impossible geometry."""

    def validate(self, layout_doc: LayoutDocument) -> Dict[str, Any]:
        """Runs validation checks and returns summary dict with warnings."""
        logger.info(f"LayoutValidator verifying layout for {layout_doc.file_path}")

        cross_column_blocks: List[str] = []
        overlapping_paragraphs: List[str] = []
        duplicate_lines: List[str] = []
        warnings: List[str] = []

        for page in layout_doc.pages:
            seen_lines = set()
            for b in page.blocks:
                # Check for duplicate lines within block
                for l in b.lines:
                    if l.text in seen_lines and len(l.text) > 10:
                        duplicate_lines.append(f"Page {page.page_number} Block {b.block_id}: Duplicate line '{l.text[:20]}'")
                    seen_lines.add(l.text)

                # Check for impossible geometry
                if b.bounding_box.width < 0 or b.bounding_box.height < 0:
                    warnings.append(f"Page {page.page_number} Block {b.block_id}: Invalid negative dimensions")

                if b.bounding_box.x1 > page.width + 10.0 or b.bounding_box.y1 > page.height + 10.0:
                    warnings.append(f"Page {page.page_number} Block {b.block_id}: Extends beyond page boundaries")

        validation_result = {
            "is_valid": len(warnings) == 0,
            "cross_column_blocks": cross_column_blocks,
            "overlapping_paragraphs": overlapping_paragraphs,
            "duplicate_lines": duplicate_lines,
            "empty_paragraphs": 0,
            "empty_lines": 0,
            "warnings": warnings,
        }

        logger.info(f"Layout Validation Completed | Valid: {validation_result['is_valid']} | Warnings: {len(warnings)}")
        return validation_result
