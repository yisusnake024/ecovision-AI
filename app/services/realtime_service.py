"""
Orquestación de detección en tiempo real: frame → IA → guardado opcional Supabase.
"""
from __future__ import annotations

import uuid
from pathlib import Path
from typing import Any, Dict, TYPE_CHECKING

from app.ia.predictor import RealtimePredictor
from app.models.classification import Classification
from app.utils.frame_codec import decode_data_url_to_bgr, encode_bgr_to_jpeg_bytes
from app.utils.throttle import SaveThrottle

if TYPE_CHECKING:
    from app.services.ai_service import AIService
    from app.services.storage_service import StorageService
    from app.services.supabase_service import SupabaseService


class RealtimeService:
    def __init__(
        self,
        ai_service: "AIService",
        supabase: "SupabaseService",
        storage: "StorageService",
        upload_folder: str,
        save_min_interval_sec: float = 15.0,
        save_min_confidence: float = 0.60,
        save_stable_frames: int = 2,
        jpeg_quality: int = 85,
    ):
        self._predictor = RealtimePredictor(ai_service)
        self._supabase = supabase
        self._storage = storage
        self._upload_folder = Path(upload_folder)
        self._save_min_confidence = save_min_confidence
        self._jpeg_quality = jpeg_quality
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
        result = self._predictor.predict_bgr_frame(bgr)

        saved = False
        if allow_save and self._throttle.should_save(
            user_id,
            result["category_id"],
            result["confianza_raw"],
            self._save_min_confidence,
        ):
            try:
                saved = self._persist_snapshot(bgr, user_id, result)
            except Exception:
                result["save_error"] = True

        result["saved"] = saved
        return result

    def _persist_snapshot(self, bgr, user_id: str, result: Dict[str, Any]) -> bool:
        filename = f"live_{uuid.uuid4().hex}.jpg"
        local_path = self._upload_folder / filename
        local_path.write_bytes(encode_bgr_to_jpeg_bytes(bgr, self._jpeg_quality))

        imagen_ref = filename
        storage_path = None
        if self._storage.use_supabase:
            public_url, storage_path = self._storage.upload_local_to_supabase(
                local_path, user_id, filename
            )
            imagen_ref = public_url

        classification = Classification(
            id=str(uuid.uuid4()),
            user_id=user_id,
            imagen=imagen_ref,
            categoria=result["categoria"],
            confianza=result["confianza_raw"],
            recomendacion=result.get("recomendacion", ""),
            impacto=result.get("impacto", ""),
        )
        self._supabase.save_classification(classification, storage_path=storage_path)
        return True

    def status_payload(self) -> Dict[str, Any]:
        return {
            "system_status": self._predictor.system_status,
            "mock": self._predictor._ai.is_mock,
            "categories": [lb["id"] for lb in self._predictor._ai._labels],
        }
