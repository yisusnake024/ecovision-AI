"""Utilidades OpenCV reutilizables (crops, geometría)."""
from app.ia.cv.crops import crop_bbox, normalize_bbox
from app.ia.cv.geometry import clamp_bbox

__all__ = ["crop_bbox", "normalize_bbox", "clamp_bbox"]
