"""
Geometry Helper Utility Functions for Layout Analysis Engine.
"""

import math
from typing import Dict, Any, Tuple

def get_bbox_dict(bbox: Any) -> Dict[str, float]:
    """Helper to standardize bounding box format to dict."""
    if isinstance(bbox, dict):
        x0 = float(bbox.get("x0", 0.0))
        y0 = float(bbox.get("y0", 0.0))
        x1 = float(bbox.get("x1", 0.0))
        y1 = float(bbox.get("y1", 0.0))
    elif hasattr(bbox, "x0"):
        x0 = float(bbox.x0)
        y0 = float(bbox.y0)
        x1 = float(bbox.x1)
        y1 = float(bbox.y1)
    elif isinstance(bbox, (list, tuple)) and len(bbox) >= 4:
        x0, y0, x1, y1 = float(bbox[0]), float(bbox[1]), float(bbox[2]), float(bbox[3])
    else:
        x0 = y0 = x1 = y1 = 0.0

    width = max(0.0, x1 - x0)
    height = max(0.0, y1 - y0)
    center_x = x0 + width / 2.0
    center_y = y0 + height / 2.0

    return {
        "x0": x0,
        "y0": y0,
        "x1": x1,
        "y1": y1,
        "width": width,
        "height": height,
        "center_x": center_x,
        "center_y": center_y,
    }

def horizontal_gap(bbox1: Any, bbox2: Any) -> float:
    """Calculates horizontal gap between two bounding boxes."""
    b1 = get_bbox_dict(bbox1)
    b2 = get_bbox_dict(bbox2)
    if b1["x1"] <= b2["x0"]:
        return b2["x0"] - b1["x1"]
    elif b2["x1"] <= b1["x0"]:
        return b1["x0"] - b2["x1"]
    return 0.0  # Horizontally overlapping

def vertical_gap(bbox1: Any, bbox2: Any) -> float:
    """Calculates vertical gap between two bounding boxes."""
    b1 = get_bbox_dict(bbox1)
    b2 = get_bbox_dict(bbox2)
    if b1["y1"] <= b2["y0"]:
        return b2["y0"] - b1["y1"]
    elif b2["y1"] <= b1["y0"]:
        return b1["y0"] - b2["y1"]
    return 0.0  # Vertically overlapping

def overlap_ratio(bbox1: Any, bbox2: Any) -> float:
    """Calculates area overlap ratio relative to smaller bounding box."""
    b1 = get_bbox_dict(bbox1)
    b2 = get_bbox_dict(bbox2)

    x_left = max(b1["x0"], b2["x0"])
    y_top = max(b1["y0"], b2["y0"])
    x_right = min(b1["x1"], b2["x1"])
    y_bottom = min(b1["y1"], b2["y1"])

    if x_right < x_left or y_bottom < y_top:
        return 0.0

    intersection = (x_right - x_left) * (y_bottom - y_top)
    area1 = b1["width"] * b1["height"]
    area2 = b2["width"] * b2["height"]

    min_area = min(area1, area2)
    return intersection / min_area if min_area > 0 else 0.0

def contains(parent_bbox: Any, child_bbox: Any) -> bool:
    """Checks if parent_bbox completely contains child_bbox."""
    p = get_bbox_dict(parent_bbox)
    c = get_bbox_dict(child_bbox)
    return p["x0"] <= c["x0"] and p["y0"] <= c["y0"] and p["x1"] >= c["x1"] and p["y1"] >= c["y1"]

def intersects(bbox1: Any, bbox2: Any) -> bool:
    """Checks if two bounding boxes intersect."""
    b1 = get_bbox_dict(bbox1)
    b2 = get_bbox_dict(bbox2)
    return not (b1["x1"] < b2["x0"] or b1["x0"] > b2["x1"] or b1["y1"] < b2["y0"] or b1["y0"] > b2["y1"])

def alignment_score(bbox1: Any, bbox2: Any) -> float:
    """Calculates left-alignment score between two bounding boxes (1.0 = perfect match)."""
    b1 = get_bbox_dict(bbox1)
    b2 = get_bbox_dict(bbox2)
    diff = abs(b1["x0"] - b2["x0"])
    return max(0.0, 1.0 - (diff / 20.0))

def distance(point1: Tuple[float, float], point2: Tuple[float, float]) -> float:
    """Calculates Euclidean distance between two (x, y) points."""
    return math.hypot(point1[0] - point2[0], point1[1] - point2[1])

def center_distance(bbox1: Any, bbox2: Any) -> float:
    """Calculates distance between center points of two bounding boxes."""
    b1 = get_bbox_dict(bbox1)
    b2 = get_bbox_dict(bbox2)
    return distance((b1["center_x"], b1["center_y"]), (b2["center_x"], b2["center_y"]))

def within_tolerance(val1: float, val2: float, tolerance: float = 3.0) -> bool:
    """Checks if two numeric values are within a specified tolerance."""
    return abs(val1 - val2) <= tolerance
