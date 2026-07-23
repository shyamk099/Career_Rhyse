"""
Upgraded Reading Order Detector Component with block-by-block sequential reading_order_index assignment.
"""

from typing import List
from ..models.layout import TextBlock, ReadingOrder
from ..utils.logger import setup_logger

logger = setup_logger("RPI.ReadingOrderDetector")

class ReadingOrderDetector:
    """Computes logical reading order traversal and updates reading_order_index on every block."""

    def determine_reading_order(self, blocks: List[TextBlock], column_count: int) -> ReadingOrder:
        """
        Determines logical sequence of block IDs and assigns reading_order_index to each block.
        """
        logger.info(f"ReadingOrderDetector computing block traversal order for column_count={column_count}")

        if not blocks:
            return ReadingOrder(order_type="top_to_bottom", sequence=[])

        if column_count > 1:
            # Sort multi-column blocks by column index first, then top Y coordinate (y0)
            sorted_blocks = sorted(blocks, key=lambda b: (b.column_index, b.bounding_box.y0, b.bounding_box.x0))
            order_type = "multi_column"
        else:
            # Sort single-column blocks top-to-bottom by y0, then left-to-right by x0
            sorted_blocks = sorted(blocks, key=lambda b: (b.bounding_box.y0, b.bounding_box.x0))
            order_type = "top_to_bottom"

        sequence: List[int] = []
        for idx, block in enumerate(sorted_blocks):
            block.reading_order_index = idx
            sequence.append(block.block_id)

        return ReadingOrder(order_type=order_type, sequence=sequence)
