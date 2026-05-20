"""Rutas de detección en tiempo real (cámara web)."""
from __future__ import annotations

from flask import Blueprint, current_app, jsonify, render_template, request
from flask_login import current_user, login_required

from app.integrations.supabase.client import SupabaseClients
from app.services.realtime_service import RealtimeService
from app.services.storage_service import StorageService

realtime_bp = Blueprint("realtime", __name__)


def _realtime_service() -> RealtimeService:
    cfg = current_app.config
    clients: SupabaseClients = current_app.extensions.get("supabase_clients")
    storage = StorageService(
        cfg["UPLOAD_FOLDER"],
        cfg["ALLOWED_EXTENSIONS"],
        clients=clients,
        bucket=cfg.get("SUPABASE_STORAGE_BUCKET", "waste-images"),
        use_supabase=cfg.get("USE_SUPABASE_STORAGE", False),
    )
    return RealtimeService(
        ai_service=current_app.extensions["ai_service"],
        supabase=current_app.extensions["supabase"],
        storage=storage,
        upload_folder=cfg["UPLOAD_FOLDER"],
        save_min_interval_sec=cfg.get("REALTIME_SAVE_INTERVAL_SEC", 15.0),
        save_min_confidence=cfg.get("REALTIME_SAVE_MIN_CONFIDENCE", 0.60),
        save_stable_frames=cfg.get("REALTIME_SAVE_STABLE_FRAMES", 2),
        jpeg_quality=cfg.get("REALTIME_JPEG_QUALITY", 85),
    )


@realtime_bp.route("/")
@realtime_bp.route("/camera")
@login_required
def camera_page():
    cfg = current_app.config
    return render_template(
        "realtime/camera.html",
        predict_interval_ms=cfg.get("REALTIME_PREDICT_INTERVAL_MS", 900),
        frame_quality=cfg.get("REALTIME_FRAME_QUALITY", 0.65),
        max_frame_width=cfg.get("REALTIME_MAX_FRAME_WIDTH", 640),
    )


@realtime_bp.route("/api/status")
@login_required
def api_status():
    return jsonify(_realtime_service().status_payload())


@realtime_bp.route("/api/predict", methods=["POST"])
@login_required
def api_predict():
    data = request.get_json(silent=True) or {}
    frame = data.get("frame") or data.get("image")
    if not frame:
        return jsonify({"error": "Falta el frame (data URL)."}), 400

    allow_save = data.get("save", True)
    try:
        result = _realtime_service().process_frame(
            frame,
            str(current_user.id),
            allow_save=bool(allow_save),
        )
        return jsonify(result)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception:
        current_app.logger.exception("Error en predicción en tiempo real")
        return jsonify({"error": "Error interno al analizar el frame."}), 500
