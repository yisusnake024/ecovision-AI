"""Configuración multi-entorno."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


class BaseConfig:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-change-in-production")
    SUPABASE_URL = os.environ.get("SUPABASE_URL", "").rstrip("/")
    SUPABASE_ANON_KEY = os.environ.get("SUPABASE_ANON_KEY") or os.environ.get("SUPABASE_KEY", "")
    SUPABASE_KEY = SUPABASE_ANON_KEY  # alias retrocompatible
    SUPABASE_SERVICE_ROLE_KEY = os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "")
    SUPABASE_STORAGE_BUCKET = os.environ.get("SUPABASE_STORAGE_BUCKET", "waste-images")
    SUPABASE_ENABLED = os.environ.get("SUPABASE_ENABLED", "true").lower() in ("1", "true", "yes")
    USE_SUPABASE_STORAGE = os.environ.get("USE_SUPABASE_STORAGE", "true").lower() in ("1", "true", "yes")
    MODEL_PATH = os.environ.get("MODEL_PATH", "ai_models/modelo_residuos.keras")
    CONFIDENCE_THRESHOLD = float(os.environ.get("CONFIDENCE_THRESHOLD", "0.75"))
    # TTA (espejo horizontal): puede cambiar la clase en fotos ambiguas; desactivado por defecto
    PREDICTION_USE_TTA = os.environ.get("PREDICTION_USE_TTA", "false").lower() in ("1", "true", "yes")
    # Botellas transparentes: si plástico y vidrio están muy cerca, favorece vidrio (confusión frecuente del modelo)
    GLASS_PLASTIC_RESOLVER = os.environ.get("GLASS_PLASTIC_RESOLVER", "true").lower() in (
        "1",
        "true",
        "yes",
    )
    # Tiempo real (cámara web)
    REALTIME_PREDICT_INTERVAL_MS = int(os.environ.get("REALTIME_PREDICT_INTERVAL_MS", "900"))
    REALTIME_FRAME_QUALITY = float(os.environ.get("REALTIME_FRAME_QUALITY", "0.65"))
    REALTIME_MAX_FRAME_WIDTH = int(os.environ.get("REALTIME_MAX_FRAME_WIDTH", "640"))
    REALTIME_SAVE_INTERVAL_SEC = float(os.environ.get("REALTIME_SAVE_INTERVAL_SEC", "15"))
    REALTIME_SAVE_MIN_CONFIDENCE = float(os.environ.get("REALTIME_SAVE_MIN_CONFIDENCE", "0.60"))
    REALTIME_SAVE_STABLE_FRAMES = int(os.environ.get("REALTIME_SAVE_STABLE_FRAMES", "2"))
    REALTIME_JPEG_QUALITY = int(os.environ.get("REALTIME_JPEG_QUALITY", "85"))
    # Detección híbrida YOLO + Keras (/hybrid)
    YOLO_ENABLED = os.environ.get("YOLO_ENABLED", "true").lower() in ("1", "true", "yes")
    YOLO_MODEL_PATH = os.environ.get("YOLO_MODEL_PATH", "ai_models/yolov8n.pt")
    YOLO_CONF_THRESHOLD = float(os.environ.get("YOLO_CONF_THRESHOLD", "0.35"))
    YOLO_IOU_THRESHOLD = float(os.environ.get("YOLO_IOU_THRESHOLD", "0.45"))
    YOLO_IMG_SIZE = int(os.environ.get("YOLO_IMG_SIZE", "320"))
    YOLO_MAX_DETECTIONS = int(os.environ.get("YOLO_MAX_DETECTIONS", "8"))
    YOLO_DEVICE = os.environ.get("YOLO_DEVICE", "")
    HYBRID_COMBINE_MODE = os.environ.get("HYBRID_COMBINE_MODE", "multiply")
    HYBRID_FALLBACK_FULL_FRAME = os.environ.get("HYBRID_FALLBACK_FULL_FRAME", "true").lower() in (
        "1",
        "true",
        "yes",
    )
    HYBRID_CROP_PADDING = float(os.environ.get("HYBRID_CROP_PADDING", "0.05"))
    HYBRID_PREDICT_INTERVAL_MS = int(os.environ.get("HYBRID_PREDICT_INTERVAL_MS", "1100"))
    HYBRID_YOLO_EVERY_N_FRAMES = int(os.environ.get("HYBRID_YOLO_EVERY_N_FRAMES", "2"))
    MAX_CONTENT_LENGTH = int(os.environ.get("MAX_UPLOAD_SIZE", 16 * 1024 * 1024))
    UPLOAD_FOLDER = str(BASE_DIR / "app" / "static" / "uploads")
    ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}
    WTF_CSRF_ENABLED = True
    SESSION_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_DURATION = 60 * 60 * 24 * 14


class DevelopmentConfig(BaseConfig):
    DEBUG = True


class ProductionConfig(BaseConfig):
    DEBUG = False


class TestingConfig(BaseConfig):
    TESTING = True
    WTF_CSRF_ENABLED = False
    UPLOAD_FOLDER = str(BASE_DIR / "tests" / "uploads")
    YOLO_ENABLED = False


config = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "testing": TestingConfig,
}
