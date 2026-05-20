"""
Clasificador Keras — envuelve AIService para crops y frames completos.

No duplica la carga del modelo: reutiliza el singleton AIService de Flask.
"""
from __future__ import annotations

from typing import Any, Dict, TYPE_CHECKING

import numpy as np

from app.ia.preprocess import preprocess_bgr_frame

if TYPE_CHECKING:
    from app.services.ai_service import AIService


class KerasClassifier:
    """Refinamiento de categoría de residuo con modelo_residuos.keras."""

    def __init__(self, ai_service: "AIService"):
        self._ai = ai_service

    @property
    def is_ready(self) -> bool:
        return self._ai.is_loaded

    @property
    def is_mock(self) -> bool:
        return self._ai.is_mock

    def classify_bgr_crop(self, bgr_crop: np.ndarray, *, use_tta: bool = False) -> Dict[str, Any]:
        """Clasifica un recorte BGR → dict con category_id, confidence, top_k, etc."""
        tensor = preprocess_bgr_frame(bgr_crop)
        return self._ai.predict_image(tensor, use_tta=use_tta)

    def classify_tensor(self, tensor: np.ndarray, *, use_tta: bool = False) -> Dict[str, Any]:
        """Clasifica tensor ya preprocesado (224×224, [0,1])."""
        return self._ai.predict_image(tensor, use_tta=use_tta)
