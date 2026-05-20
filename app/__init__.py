"""Application factory de EcoVision AI."""
import logging
import os
from pathlib import Path

from flask import Flask

from app.config import config
from app.extensions import init_extensions, login_manager

logger = logging.getLogger(__name__)


def create_app(config_name=None):
    if config_name is None:
        config_name = os.environ.get("FLASK_CONFIG", "development")

    app = Flask(__name__)
    app.config.from_object(config[config_name])

    upload_path = Path(app.config["UPLOAD_FOLDER"])
    upload_path.mkdir(parents=True, exist_ok=True)

    init_extensions(app)

    from app.integrations.supabase.client import SupabaseClients
    from app.services.supabase_service import SupabaseService

    clients = SupabaseClients(
        url=app.config.get("SUPABASE_URL", ""),
        anon_key=app.config.get("SUPABASE_ANON_KEY", ""),
        service_role_key=app.config.get("SUPABASE_SERVICE_ROLE_KEY", ""),
    )
    allow_local = app.testing or os.environ.get("SUPABASE_LOCAL_FALLBACK", "true").lower() in (
        "1",
        "true",
        "yes",
    )
    supabase = SupabaseService(clients, allow_local_fallback=allow_local)
    app.extensions["supabase_clients"] = clients

    @login_manager.user_loader
    def load_user(user_id):
        return supabase.get_user_by_id(user_id)

    app.extensions["supabase"] = supabase

    from app.services.ai_service import AIService

    ai_service = AIService(
        app.config["MODEL_PATH"],
        app.config["CONFIDENCE_THRESHOLD"],
        use_tta=app.config.get("PREDICTION_USE_TTA", False),
        resolve_glass_plastic=app.config.get("GLASS_PLASTIC_RESOLVER", True),
    )
    app.extensions["ai_service"] = ai_service
    if ai_service.is_mock:
        logger.warning(
            "EcoVision IA en modo DEMO. Modelo: %s. Error: %s",
            ai_service.model_path,
            ai_service._load_error or "sin etiquetas",
        )
    else:
        logger.info("EcoVision IA lista (%d categorías)", len(ai_service._labels))

    from app.ia.yolo.detector import YOLODetector
    from app.services.hybrid_service import HybridService, build_hybrid_pipeline

    yolo_detector = YOLODetector(
        app.config["YOLO_MODEL_PATH"],
        conf_threshold=app.config.get("YOLO_CONF_THRESHOLD", 0.35),
        iou_threshold=app.config.get("YOLO_IOU_THRESHOLD", 0.45),
        img_size=app.config.get("YOLO_IMG_SIZE", 320),
        max_detections=app.config.get("YOLO_MAX_DETECTIONS", 8),
        device=app.config.get("YOLO_DEVICE", ""),
        enabled=app.config.get("YOLO_ENABLED", True),
    )
    if app.config.get("YOLO_ENABLED", True) and not yolo_detector.is_ready:
        logger.warning(
            "YOLO no disponible (%s). Híbrido usará solo Keras en frame completo.",
            yolo_detector._load_error,
        )

    pipeline = build_hybrid_pipeline(ai_service, yolo_detector, app.config)
    from app.integrations.supabase.client import SupabaseClients as _SC
    from app.services.storage_service import StorageService as _SS

    _clients: _SC = app.extensions["supabase_clients"]
    _storage = _SS(
        app.config["UPLOAD_FOLDER"],
        app.config["ALLOWED_EXTENSIONS"],
        clients=_clients,
        bucket=app.config.get("SUPABASE_STORAGE_BUCKET", "waste-images"),
        use_supabase=app.config.get("USE_SUPABASE_STORAGE", False),
    )
    hybrid_service = HybridService(
        pipeline,
        supabase,
        _storage,
        app.config["UPLOAD_FOLDER"],
        save_min_interval_sec=app.config.get("REALTIME_SAVE_INTERVAL_SEC", 15.0),
        save_min_confidence=app.config.get("REALTIME_SAVE_MIN_CONFIDENCE", 0.60),
        save_stable_frames=app.config.get("REALTIME_SAVE_STABLE_FRAMES", 2),
        jpeg_quality=app.config.get("REALTIME_JPEG_QUALITY", 85),
        yolo_every_n_frames=app.config.get("HYBRID_YOLO_EVERY_N_FRAMES", 2),
    )
    app.extensions["yolo_detector"] = yolo_detector
    app.extensions["hybrid_pipeline"] = pipeline
    app.extensions["hybrid_service"] = hybrid_service

    from app.routes import register_blueprints

    register_blueprints(app)

    @app.context_processor
    def inject_globals():
        return {"app_name": "EcoVision AI"}

    return app
