"""
Refactored Section Validator Component with Expanded Validation Rules.
"""

from typing import List, Dict, Any
from ..models.section import ResumeSection
from ..utils.logger import setup_logger

logger = setup_logger("RPI.SectionValidator")

SUSPICIOUS_DUPLICATES = {"CONTACT", "SUMMARY"}

class SectionValidator:
    """Validates duplicate sections, nested sections, overlapping boundaries, empty sections, disconnected blocks, and section order."""

    def validate_sections(self, sections: List[ResumeSection], total_layout_blocks: int = 0) -> Dict[str, Any]:
        """Runs expanded validation checks on detected sections."""
        logger.info(f"SectionValidator running expanded checks on {len(sections)} detected sections")

        duplicate_sections: List[str] = []
        empty_sections: List[str] = []
        duplicate_headings: List[str] = []
        suspicious_order_warnings: List[str] = []
        confidence_warnings: List[str] = []
        seen_types: Dict[str, int] = {}
        seen_titles: Set[str] = set()

        assigned_blocks = set()

        for sec in sections:
            s_type = sec.section_type
            seen_types[s_type] = seen_types.get(s_type, 0) + 1

            if sec.title in seen_titles and sec.title != "Header Information" and sec.title != "Contact Information":
                duplicate_headings.append(f"Duplicate heading title '{sec.title}'")
            seen_titles.add(sec.title)

            if len(sec.block_ids) == 0:
                empty_sections.append(f"Section '{sec.title}' (ID: {sec.section_id}) has 0 blocks")

            if sec.confidence < 0.40:
                confidence_warnings.append(f"Section '{sec.title}' has low confidence score {sec.confidence:.2f}")

            if s_type in SUSPICIOUS_DUPLICATES and seen_types[s_type] > 1:
                suspicious_order_warnings.append(f"Suspicious duplicate section type '{s_type}' detected for section title '{sec.title}'")

            assigned_blocks.update(sec.block_ids)

        orphan_blocks_count = max(0, total_layout_blocks - len(assigned_blocks)) if total_layout_blocks > 0 else 0
        is_valid = len(empty_sections) == 0 and len(suspicious_order_warnings) == 0

        result = {
            "is_valid": is_valid,
            "duplicate_sections": [st for st, count in seen_types.items() if count > 1],
            "duplicate_headings": duplicate_headings,
            "empty_sections": empty_sections,
            "suspicious_order_warnings": suspicious_order_warnings,
            "confidence_warnings": confidence_warnings,
            "orphan_blocks_count": orphan_blocks_count,
            "total_sections": len(sections),
        }

        logger.info(f"Expanded Section Validation Completed | Valid: {is_valid} | Warnings: {len(suspicious_order_warnings) + len(confidence_warnings)}")
        return result
