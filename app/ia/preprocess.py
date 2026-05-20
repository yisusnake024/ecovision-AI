"""
Preprocesamiento OpenCV para frames en tiempo real.

Alineado con entrenamiento Keras: RGB 224×224, INTER_LINEAR, escala [0, 1].
"""
from __future__ import annotations

import cv2
import numpy as np

IMG_SIZE = (224, 224)


def preprocess_bgr_frame(bgr: np.ndarray) -> np.ndarray:
    """
    BGR (OpenCV) → tensor float32 (224, 224, 3) en [0, 1].
    """
    if bgr is None or bgr.size == 0:
        raise ValueError("Frame vacío.")
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    resized = cv2.resize(rgb, IMG_SIZE, interpolation=cv2.INTER_LINEAR)
    return resized.astype(np.float32) / 255.0


def preprocess_rgb_array(rgb: np.ndarray) -> np.ndarray:
    """RGB ndarray → tensor de inferencia."""
    if rgb is None or rgb.size == 0:
        raise ValueError("Frame vacío.")
    resized = cv2.resize(rgb, IMG_SIZE, interpolation=cv2.INTER_LINEAR)
    return resized.astype(np.float32) / 255.0
