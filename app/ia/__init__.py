"""Módulo de visión artificial (preprocesamiento OpenCV + predicción)."""
from app.ia.predictor import RealtimePredictor
from app.ia.preprocess import preprocess_bgr_frame

__all__ = ["RealtimePredictor", "preprocess_bgr_frame"]
