"""
Detector YOLOv8 (Ultralytics) — localización de objetos en frame/imagen.

Carga lazy del modelo; si falla, el pipeline híbrido puede usar solo Keras.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Tuple

import numpy as np

from app.ia.cv.geometry import clamp_bbox

logger = logging.getLogger(__name__)

BBox = Tuple[int, int, int, int]
_REPO_ROOT = Path(__file__).resolve().parent.parent.parent.parent


@dataclass
class YOLODetection:
    """Una detección YOLO en coordenadas de píxel."""

    bbox: BBox
    confidence: float
    class_id: int
    class_name: str


class YOLODetector:
    def __init__(
        self,
        model_path: str,
        conf_threshold: float = 0.35,
        iou_threshold: float = 0.45,
        img_size: int = 320,
        max_detections: int = 8,
        device: str = "",
        enabled: bool = True,
    ):
        self.model_path = Path(model_path)
        if not self.model_path.is_absolute():
            self.model_path = _REPO_ROOT / self.model_path
        self.conf_threshold = conf_threshold
        self.iou_threshold = iou_threshold
        self.img_size = img_size
        self.max_detections = max_detections
        self.device = device or None
        self._enabled = enabled
        self._model = None
        self._load_error: Optional[str] = None
        if self._enabled:
            self._try_load()
        else:
            self._load_error = "YOLO deshabilitado por configuración"

    @property
    def is_ready(self) -> bool:
        return self._model is not None

    def _try_load(self):
        try:
            from ultralytics import YOLO

            path = str(self.model_path)
            # yolov8n.pt se descarga automáticamente si no existe
            self._model = YOLO(path)
            logger.info("YOLO cargado: %s", self.model_path.name)
        except ImportError:
            self._load_error = "ultralytics no instalado. pip install ultralytics"
            logger.warning(self._load_error)
        except Exception as exc:
            self._load_error = str(exc)
            logger.exception("No se pudo cargar YOLO: %s", self.model_path)

    def detect(self, bgr: np.ndarray) -> List[YOLODetection]:
        """
        Ejecuta inferencia YOLO sobre un frame BGR.

        Returns:
            Lista de detecciones ordenadas por confianza descendente.
        """
        if self._model is None:
            return []
        if bgr is None or bgr.size == 0:
            raise ValueError("Frame vacío para YOLO.")

        h, w = bgr.shape[:2]
        try:
            results = self._model.predict(
                source=bgr,
                conf=self.conf_threshold,
                iou=self.iou_threshold,
                imgsz=self.img_size,
                max_det=self.max_detections,
                verbose=False,
                device=self.device,
            )
        except Exception as exc:
            logger.exception("Error en inferencia YOLO")
            raise RuntimeError(f"Error en detección YOLO: {exc}") from exc

        out: List[YOLODetection] = []
        if not results:
            return out

        r0 = results[0]
        if r0.boxes is None or len(r0.boxes) == 0:
            return out

        names = r0.names or {}
        for box in r0.boxes:
            xyxy = box.xyxy[0].cpu().numpy()
            x1, y1, x2, y2 = clamp_bbox(
                int(xyxy[0]), int(xyxy[1]), int(xyxy[2]), int(xyxy[3]), w, h
            )
            conf = float(box.conf[0].cpu().numpy())
            cls_id = int(box.cls[0].cpu().numpy())
            out.append(
                YOLODetection(
                    bbox=(x1, y1, x2, y2),
                    confidence=conf,
                    class_id=cls_id,
                    class_name=str(names.get(cls_id, f"class_{cls_id}")),
                )
            )

        out.sort(key=lambda d: d.confidence, reverse=True)
        return out
