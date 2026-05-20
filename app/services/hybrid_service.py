"""
Servicio de detección híbrida YOLO + Keras para cámara e imágenes.

Orquesta: frame → HybridPipeline → guardado opcional Supabase.
No modifica RealtimeService ni las rutas /realtime existentes.
"""
from __future__ import annotations

import uuid
from pathlib import Path
from typing import Any, Dict, TYPE_CHECKING

from app.ia.hybrid.pipeline import HybridPipeline
from app.models.classification import Classification
from app.utils.frame_codec import decode_data_url_to_bgr, encode_bgr_to_jpeg_bytes
from app.utils.throttle import SaveThrottle

if TYPE_CHECKING:
    from app.ia.hybrid.pipeline import HybridPipeline as HybridPipelineType
    from app.ia.yolo.detector import YOLODetector
    from app.services.ai_service import AIService
    from app.services.storage_service import StorageService
    from app.services.supabase_service import SupabaseService


class HybridService:
    def __init__(
        self,
        pipeline: "HybridPipelineType",
        supabase: "SupabaseService",
        storage: "StorageService",
        upload_folder: str,
        *,
        save_min_interval_sec: float = 15.0,
        save_min_confidence: float = 0.60,
        save_stable_frames: int = 2,
        jpeg_quality: int = 85,
        yolo_every_n_frames: int = 1,
    ):
        self._pipeline = pipeline
        self._supabase = supabase
        self._storage = storage
        self._upload_folder = Path(upload_folder)
        self._save_min_confidence = save_min_confidence
        self._jpeg_quality = jpeg_quality
        self._yolo_every_n = max(1, yolo_every_n_frames)
        self._frame_counter = 0
        self._throttle = SaveThrottle(
            min_interval_sec=save_min_interval_sec,
            stable_frames=save_stable_frames,
        )

    def process_frame(
        self,
        data_url: str,
        user_id: str,
        *,
        allow_save: bool = True,
    ) -> Dict[str, Any]:
        bgr = decode_data_url_to_bgr(data_url)
        self._frame_counter += 1

        # Optimización: saltar YOLO cada N frames (solo Keras en frame completo)
        use_yolo = self._frame_counter % self._yolo_every_n == 0
        result = self._pipeline.process_bgr(bgr, use_tta=False, use_yolo=use_yolo)
        result["yolo_skipped"] = not use_yolo

        result["origen"] = "hybrid_realtime"
        result["system_status"] = self._system_status(result)

        saved = False
        cat_id = result.get("category_id", "")
        conf_raw = float(result.get("confianza_raw", 0))

        if allow_save and cat_id and self._throttle.should_save(
            user_id, cat_id, conf_raw, self._save_min_confidence
        ):
            try:
                saved = self._persist_snapshot(bgr, user_id, result)
            except Exception:
                result["save_error"] = True

        result["saved"] = saved
        return result

    def process_image_path(self, image_path: Path, user_id: str) -> Dict[str, Any]:
        """Análisis híbrido de imagen en disco (subida)."""
        import cv2

        bgr = cv2.imread(str(image_path))
        if bgr is None:
            raise ValueError("No se pudo leer la imagen (archivo corrupto).")
        result = self._pipeline.process_bgr(bgr, use_tta=False)
        result["origen"] = "hybrid_upload"
        result["system_status"] = self._system_status(result)
        return result

    def _persist_snapshot(self, bgr, user_id: str, result: Dict[str, Any]) -> bool:
        filename = f"hybrid_{uuid.uuid4().hex}.jpg"
        local_path = self._upload_folder / filename
        local_path.write_bytes(encode_bgr_to_jpeg_bytes(bgr, self._jpeg_quality))

        imagen_ref = filename
        storage_path = None
        if self._storage.use_supabase:
            public_url, storage_path = self._storage.upload_local_to_supabase(
                local_path, user_id, filename
            )
            imagen_ref = public_url

        mode = result.get("mode", "hybrid")
        n_det = result.get("detection_count", 0)
        rec_prefix = f"[Híbrido {mode}] {n_det} objeto(s). "
        recomendacion = rec_prefix + (result.get("recomendacion") or "")

        display_name = result.get("categoria", "Desconocido")
        if result.get("uncertain"):
            display_name = f"{display_name} (poca confianza)"

        classification = Classification(
            id=str(uuid.uuid4()),
            user_id=user_id,
            imagen=imagen_ref,
            categoria=display_name,
            confianza=float(result.get("confianza_raw", 0)),
            recomendacion=recomendacion,
            impacto=result.get("impacto", ""),
        )
        self._supabase.save_classification(classification, storage_path=storage_path)
        result["classification_id"] = classification.id
        return True

    def status_payload(self) -> Dict[str, Any]:
        return {
            "system_status": self._pipeline_status(),
            "yolo_ready": self._pipeline.yolo_ready,
            "keras_ready": self._pipeline.keras_ready,
            "keras_mock": self._pipeline._keras.is_mock,
            "mode": "hybrid",
            "categories": [
                lb["id"] for lb in self._pipeline._keras._ai._labels
            ],
        }

    def _pipeline_status(self) -> str:
        if self._pipeline._keras.is_mock:
            return "demo"
        if self._pipeline.keras_ready:
            return "ready"
        return "error"

    @staticmethod
    def _system_status(result: Dict[str, Any]) -> str:
        if result.get("keras_mock") or result.get("mock"):
            return "demo"
        if result.get("keras_ready", True):
            return "ready"
        return "error"


def build_hybrid_pipeline(ai_service: "AIService", yolo: "YOLODetector", config) -> HybridPipeline:
    return HybridPipeline(
        ai_service,
        yolo,
        combine_mode=config.get("HYBRID_COMBINE_MODE", "multiply"),
        fallback_full_frame=config.get("HYBRID_FALLBACK_FULL_FRAME", True),
        crop_padding=float(config.get("HYBRID_CROP_PADDING", 0.05)),
    )
