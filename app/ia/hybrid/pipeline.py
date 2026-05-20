"""
Pipeline híbrido: YOLO localiza → OpenCV recorta → Keras clasifica/refina.

Si YOLO no detecta nada o no está cargado, hace fallback al frame completo
(comportamiento compatible con /realtime actual).
"""
from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Literal, Optional, TYPE_CHECKING

import numpy as np

from app.ia.cv.crops import crop_bbox, normalize_bbox
from app.ia.keras.classifier import KerasClassifier
from app.ia.yolo.detector import YOLODetector

if TYPE_CHECKING:
    from app.services.ai_service import AIService

logger = logging.getLogger(__name__)

CombineMode = Literal["multiply", "mean", "keras_only"]


@dataclass
class HybridObjectResult:
    """Resultado fusionado para un objeto detectado."""

    bbox_norm: Dict[str, float]
    bbox_px: tuple
    yolo_label: str
    yolo_confidence: float
    category_id: str
    category_name: str
    keras_confidence: float
    confidence_combined: float
    emoji: str = ""
    badge_class: str = ""
    recomendacion: str = ""
    impacto: str = ""
    uncertain: bool = False
    mock: bool = False
    top_k: List[Dict] = field(default_factory=list)
    resolver_note: Optional[str] = None

    def to_api_dict(self) -> Dict[str, Any]:
        return {
            "bbox": self.bbox_norm,
            "yolo_label": self.yolo_label,
            "yolo_confianza": round(self.yolo_confidence * 100, 1),
            "categoria": self.category_name,
            "category_id": self.category_id,
            "confianza": round(self.confidence_combined * 100, 1),
            "confianza_keras": round(self.keras_confidence * 100, 1),
            "uncertain": self.uncertain,
            "mock": self.mock,
            "emoji": self.emoji,
            "badge_class": self.badge_class,
            "recomendacion": self.recomendacion,
            "impacto": self.impacto,
            "top_k": [
                {
                    "id": t.get("id", ""),
                    "name": t.get("name", ""),
                    "confianza": round(float(t["confidence"]) * 100, 1),
                }
                for t in self.top_k
            ],
            "resolver_note": self.resolver_note,
        }


class HybridPipeline:
    def __init__(
        self,
        ai_service: "AIService",
        yolo: YOLODetector,
        *,
        combine_mode: CombineMode = "multiply",
        fallback_full_frame: bool = True,
        crop_padding: float = 0.05,
    ):
        self._keras = KerasClassifier(ai_service)
        self._yolo = yolo
        self.combine_mode = combine_mode
        self.fallback_full_frame = fallback_full_frame
        self.crop_padding = crop_padding

    @property
    def yolo_ready(self) -> bool:
        return self._yolo.is_ready

    @property
    def keras_ready(self) -> bool:
        return self._keras.is_ready

    def _combine_confidence(
        self, yolo_conf: float, keras_conf: float
    ) -> float:
        if self.combine_mode == "keras_only":
            return keras_conf
        if self.combine_mode == "mean":
            return (yolo_conf + keras_conf) / 2.0
        return yolo_conf * keras_conf

    def process_bgr(
        self,
        bgr: np.ndarray,
        *,
        use_tta: bool = False,
        use_yolo: bool = True,
    ) -> Dict[str, Any]:
        """
        Procesa un frame BGR completo.

        Returns:
            dict con detections[], primary{}, latency_ms, mode, counts
        """
        t0 = time.perf_counter()
        h, w = bgr.shape[:2]
        yolo_dets = []
        yolo_error = None

        if use_yolo and self._yolo.is_ready:
            try:
                yolo_dets = self._yolo.detect(bgr)
            except Exception as exc:
                yolo_error = str(exc)
                logger.warning("YOLO falló, fallback Keras: %s", exc)

        objects: List[HybridObjectResult] = []

        if yolo_dets:
            for det in yolo_dets:
                try:
                    crop = crop_bbox(bgr, det.bbox, padding=self.crop_padding)
                    keras_raw = self._keras.classify_bgr_crop(crop, use_tta=use_tta)
                except ValueError as exc:
                    logger.debug("Crop omitido: %s", exc)
                    continue

                k_conf = float(keras_raw["confidence"])
                combined = self._combine_confidence(det.confidence, k_conf)
                objects.append(
                    HybridObjectResult(
                        bbox_norm=normalize_bbox(det.bbox, w, h),
                        bbox_px=det.bbox,
                        yolo_label=det.class_name,
                        yolo_confidence=det.confidence,
                        category_id=keras_raw["category_id"],
                        category_name=keras_raw["category_name"],
                        keras_confidence=k_conf,
                        confidence_combined=combined,
                        emoji=keras_raw.get("emoji", ""),
                        badge_class=keras_raw.get("badge_class", ""),
                        recomendacion=keras_raw.get("recommendation", ""),
                        impacto=keras_raw.get("impact", ""),
                        uncertain=keras_raw.get("uncertain", False),
                        mock=keras_raw.get("mock", False),
                        top_k=keras_raw.get("top_k", []),
                        resolver_note=keras_raw.get("resolver_note"),
                    )
                )
        elif self.fallback_full_frame:
            from app.ia.preprocess import preprocess_bgr_frame

            tensor = preprocess_bgr_frame(bgr)
            keras_raw = self._keras.classify_tensor(tensor, use_tta=use_tta)
            k_conf = float(keras_raw["confidence"])
            full_bbox = (0, 0, w, h)
            objects.append(
                HybridObjectResult(
                    bbox_norm=normalize_bbox(full_bbox, w, h),
                    bbox_px=full_bbox,
                    yolo_label="frame_completo",
                    yolo_confidence=1.0,
                    category_id=keras_raw["category_id"],
                    category_name=keras_raw["category_name"],
                    keras_confidence=k_conf,
                    confidence_combined=k_conf,
                    emoji=keras_raw.get("emoji", ""),
                    badge_class=keras_raw.get("badge_class", ""),
                    recomendacion=keras_raw.get("recommendation", ""),
                    impacto=keras_raw.get("impact", ""),
                    uncertain=keras_raw.get("uncertain", False),
                    mock=keras_raw.get("mock", False),
                    top_k=keras_raw.get("top_k", []),
                    resolver_note=keras_raw.get("resolver_note"),
                )
            )

        objects.sort(key=lambda o: o.confidence_combined, reverse=True)
        primary = objects[0] if objects else None
        latency_ms = int((time.perf_counter() - t0) * 1000)

        mode = "hybrid"
        if not self._yolo.is_ready:
            mode = "keras_only"
        elif not yolo_dets and self.fallback_full_frame:
            mode = "keras_fallback"
        elif yolo_dets:
            mode = "hybrid"

        payload: Dict[str, Any] = {
            "mode": mode,
            "detection_count": len(objects),
            "detections": [o.to_api_dict() for o in objects],
            "latency_ms": latency_ms,
            "yolo_ready": self._yolo.is_ready,
            "keras_ready": self._keras.is_ready,
            "keras_mock": self._keras.is_mock,
            "yolo_error": yolo_error,
        }

        if primary:
            primary_dict = primary.to_api_dict()
            payload.update(
                {
                    "categoria": primary_dict["categoria"],
                    "category_id": primary_dict["category_id"],
                    "confianza": primary_dict["confianza"],
                    "confianza_raw": primary.confidence_combined,
                    "confianza_keras": primary_dict["confianza_keras"],
                    "uncertain": primary_dict["uncertain"],
                    "mock": primary_dict["mock"],
                    "emoji": primary_dict["emoji"],
                    "badge_class": primary_dict["badge_class"],
                    "recomendacion": primary_dict["recomendacion"],
                    "impacto": primary_dict["impacto"],
                    "top_k": primary_dict["top_k"],
                    "resolver_note": primary_dict["resolver_note"],
                    "primary_bbox": primary_dict["bbox"],
                }
            )

        return payload
