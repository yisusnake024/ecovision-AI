"""
Predicción IA en tiempo real — envuelve AIService (modelo .keras en memoria).
"""
from __future__ import annotations

import time
from typing import Any, Dict, TYPE_CHECKING

from app.ia.preprocess import preprocess_bgr_frame

if TYPE_CHECKING:
    from app.services.ai_service import AIService


class RealtimePredictor:
    """Inferencia por frame; reutiliza el singleton AIService de Flask."""

    def __init__(self, ai_service: "AIService"):
        self._ai = ai_service

    @property
    def is_ready(self) -> bool:
        return self._ai.is_loaded and not self._ai.is_mock

    @property
    def system_status(self) -> str:
        if self._ai.is_mock:
            return "demo"
        if self._ai.is_loaded:
            return "ready"
        return "error"

    def predict_bgr_frame(self, bgr) -> Dict[str, Any]:
        """Ejecuta preprocesamiento + predicción y devuelve payload API."""
        t0 = time.perf_counter()
        tensor = preprocess_bgr_frame(bgr)
        raw = self._ai.predict_image(tensor, use_tta=False)
        latency_ms = int((time.perf_counter() - t0) * 1000)

        conf = float(raw["confidence"])
        return {
            "categoria": raw["category_name"],
            "category_id": raw["category_id"],
            "confianza": round(conf * 100, 1),
            "confianza_raw": conf,
            "uncertain": raw.get("uncertain", False),
            "mock": raw.get("mock", False),
            "emoji": raw.get("emoji", ""),
            "badge_class": raw.get("badge_class", ""),
            "recomendacion": raw.get("recommendation", ""),
            "impacto": raw.get("impact", ""),
            "top_k": [
                {
                    "id": t.get("id", ""),
                    "name": t.get("name", ""),
                    "confianza": round(float(t["confidence"]) * 100, 1),
                }
                for t in raw.get("top_k", [])
            ],
            "resolver_note": raw.get("resolver_note"),
            "latency_ms": latency_ms,
            "system_status": self.system_status,
        }
