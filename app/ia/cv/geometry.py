"""Geometría de bounding boxes."""
from __future__ import annotations

from typing import List, Tuple

BBox = Tuple[int, int, int, int]


def clamp_bbox(x1: int, y1: int, x2: int, y2: int, width: int, height: int) -> BBox:
    """Recorta coordenadas al tamaño del frame."""
    w, h = max(1, width), max(1, height)
    x1 = max(0, min(int(x1), w - 1))
    y1 = max(0, min(int(y1), h - 1))
    x2 = max(x1 + 1, min(int(x2), w))
    y2 = max(y1 + 1, min(int(y2), h))
    return x1, y1, x2, y2
