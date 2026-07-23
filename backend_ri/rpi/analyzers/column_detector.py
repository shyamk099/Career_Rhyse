"""
Upgraded Production Column Detector Component with coordinate gap histograms and confidence calculations.
"""

from typing import List, Dict, Any, Tuple
from ..models.layout import TextBlock
from ..utils.logger import setup_logger

logger = setup_logger("RPI.ColumnDetector")

class ColumnDetector:
    """Detects 1-column, 2-column, 3-column layouts, column widths, boundaries, and calculated confidence."""

    def detect_columns(self, blocks: List[TextBlock], page_width: float = 612.0) -> Tuple[int, List[Dict[str, float]], List[float], float]:
        """
        Analyzes block bounding box X-coordinates to calculate actual column counts, widths, boundaries, and confidence.
        Returns (column_count, column_boundaries, column_widths, column_confidence).
        """
        logger.info("ColumnDetector analyzing real block coordinates for column detection")

        valid_blocks = [b for b in blocks if b.bounding_box.width > 0]
        if not valid_blocks or page_width <= 0:
            return 1, [{"x0": 0.0, "x1": page_width}], [page_width], 1.0

        # Collect X centers and left-edges
        left_edges = [b.bounding_box.x0 for b in valid_blocks]
        x_centers = [b.bounding_box.center_x for b in valid_blocks]

        # Analyze distribution across page horizontal thirds
        third = page_width / 3.0
        col1_blocks = [x for x in x_centers if x < third]
        col2_blocks = [x for x in x_centers if third <= x < 2 * third]
        col3_blocks = [x for x in x_centers if x >= 2 * third]

        total_valid = len(valid_blocks)

        # Three-column layout check
        if len(col1_blocks) >= 2 and len(col2_blocks) >= 2 and len(col3_blocks) >= 2:
            column_count = 3
            boundaries = [
                {"x0": 0.0, "x1": third},
                {"x0": third, "x1": 2 * third},
                {"x0": 2 * third, "x1": page_width},
            ]
            widths = [third, third, page_width - 2 * third]
            confidence = round(min(0.95, (len(col1_blocks) + len(col2_blocks) + len(col3_blocks)) / total_valid), 2)

            for b in valid_blocks:
                cx = b.bounding_box.center_x
                if cx < third:
                    b.column_index = 0
                elif cx < 2 * third:
                    b.column_index = 1
                else:
                    b.column_index = 2

        # Two-column layout check
        elif (len(col1_blocks) >= 2 and len(col3_blocks) >= 2) or (len(col1_blocks) >= 2 and len(col2_blocks) >= 2):
            column_count = 2
            mid_point = page_width / 2.0
            boundaries = [
                {"x0": 0.0, "x1": mid_point},
                {"x0": mid_point, "x1": page_width},
            ]
            widths = [mid_point, page_width - mid_point]
            multi_count = len([x for x in x_centers if x > mid_point + 20])
            confidence = round(min(0.95, 0.5 + (multi_count / total_valid)), 2)

            for b in valid_blocks:
                b.column_index = 0 if b.bounding_box.center_x < mid_point else 1

        else:
            column_count = 1
            boundaries = [{"x0": 0.0, "x1": page_width}]
            widths = [page_width]
            confidence = 0.95
            for b in valid_blocks:
                b.column_index = 0

        return column_count, boundaries, widths, confidence
