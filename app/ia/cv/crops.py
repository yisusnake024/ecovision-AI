"""
Recorte de regiones detectadas y normalización de coordenadas para el frontend.
"""
from __future__ import annotations

from typing import Dict, List, Tuple

import numpy as np

from app.ia.cv.geometry import clamp_bbox

BBox = Tuple[int, int, int, int]


def crop_bbox(bgr: np.ndarray, bbox: BBox, padding: float = 0.05) -> np.ndarray:
    """
    Recorta una región del frame BGR con margen opcional.

    Args:
        bgr: frame OpenCV BGR
        bbox: (x1, y1, x2, y2) en píxeles
        padding: fracción extra alrededor del box (0.05 = 5 %)
    """
    if bgr is None or bgr.size == 0:
        raise ValueError("Frame vacío para recortar.")

    h, w = bgr.shape[:2]
    x1, y1, x2, y2 = bbox
    bw, bh = x2 - x1, y2 - y1
    pad_x = int(bw * padding)
    pad_y = int(bh * padding)
    x1, y1, x2, y2 = clamp_bbox(
        x1 - pad_x, y1 - pad_y, x2 + pad_x, y2 + pad_y, w, h
    )
    crop = bgr[y1:y2, x1:x2]
    if crop.size == 0:
        raise ValueError("Recorte vacío: bounding box inválido.")
    return crop


def normalize_bbox(bbox: BBox, width: int, height: int) -> Dict[str, float]:
    """Convierte bbox píxeles → coordenadas relativas [0,1] para overlay en canvas."""
    x1, y1, x2, y2 = bbox
    w, h = max(1, width), max(1, height)
    return {
        "x": round(x1 / w, 4),
        "y": round(y1 / h, 4),
        "w": round((x2 - x1) / w, 4),
        "h": round((y2 - y1) / h, 4),
    }


def denormalize_bbox(norm: Dict[str, float], width: int, height: int) -> BBox:
    """Coordenadas relativas → píxeles."""
    w, h = max(1, width), max(1, height)
    x1 = int(norm["x"] * w)
    y1 = int(norm["y"] * h)
    x2 = int((norm["x"] + norm["w"]) * w)
    y2 = int((norm["y"] + norm["h"]) * h)
    return clamp_bbox(x1, y1, x2, y2, w, h)
