"""
Rutas de detección híbrida YOLO + Keras.

Nuevas rutas bajo /hybrid — no modifican /detect ni /realtime.
"""
from __future__ import annotations

import uuid

from flask import Blueprint, current_app, flash, jsonify, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required

from app.integrations.supabase.client import SupabaseClients
from app.models.classification import Classification
from app.services.hybrid_service import HybridService
from app.services.image_service import ImageService
from app.services.storage_service import StorageService

hybrid_bp = Blueprint("hybrid", __name__)


def _hybrid_service() -> HybridService:
    return current_app.extensions["hybrid_service"]


def _storage_and_images():
    cfg = current_app.config
    clients: SupabaseClients = current_app.extensions.get("supabase_clients")
    storage = StorageService(
        cfg["UPLOAD_FOLDER"],
        cfg["ALLOWED_EXTENSIONS"],
        clients=clients,
        bucket=cfg.get("SUPABASE_STORAGE_BUCKET", "waste-images"),
        use_supabase=cfg.get("USE_SUPABASE_STORAGE", False),
    )
    return storage, ImageService(cfg["UPLOAD_FOLDER"], cfg["ALLOWED_EXTENSIONS"])


@hybrid_bp.route("/")
@hybrid_bp.route("/monitor")
@login_required
def monitor_page():
    cfg = current_app.config
    return render_template(
        "hybrid/monitor.html",
        predict_interval_ms=cfg.get("HYBRID_PREDICT_INTERVAL_MS", 1100),
        frame_quality=cfg.get("REALTIME_FRAME_QUALITY", 0.65),
        max_frame_width=cfg.get("REALTIME_MAX_FRAME_WIDTH", 640),
    )


@hybrid_bp.route("/upload")
@login_required
def upload_page():
    return render_template("hybrid/upload.html")


@hybrid_bp.route("/api/status")
@login_required
def api_status():
    return jsonify(_hybrid_service().status_payload())


@hybrid_bp.route("/api/predict", methods=["POST"])
@login_required
def api_predict():
    data = request.get_json(silent=True) or {}
    frame = data.get("frame") or data.get("image")
    if not frame:
        return jsonify({"error": "Falta el frame (data URL)."}), 400

    allow_save = data.get("save", True)
    try:
        result = _hybrid_service().process_frame(
            frame,
            str(current_user.id),
            allow_save=bool(allow_save),
        )
        return jsonify(result)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except RuntimeError as exc:
        current_app.logger.warning("Error IA híbrida: %s", exc)
        return jsonify({"error": str(exc)}), 503
    except Exception:
        current_app.logger.exception("Error en predicción híbrida")
        return jsonify({"error": "Error interno al analizar el frame."}), 500


@hybrid_bp.route("/analyze", methods=["POST"])
@login_required
def analyze_upload():
    storage, _ = _storage_and_images()
    hybrid = _hybrid_service()
    supabase = current_app.extensions["supabase"]

    if "image" not in request.files:
        flash("Selecciona una imagen.", "error")
        return redirect(url_for("hybrid.upload_page"))

    file = request.files["image"]
    try:
        local_name, imagen_ref, storage_path = storage.save(file, str(current_user.id))
        from pathlib import Path

        local_path = Path(current_app.config["UPLOAD_FOLDER"]) / local_name
        result = hybrid.process_image_path(local_path, str(current_user.id))

        display_name = result.get("categoria", "Desconocido")
        if result.get("uncertain"):
            display_name = f"{display_name} (poca confianza)"

        classification = Classification(
            id=str(uuid.uuid4()),
            user_id=current_user.id,
            imagen=imagen_ref,
            categoria=display_name,
            confianza=float(result.get("confianza_raw", 0)),
            recomendacion=f"[Híbrido] {result.get('recomendacion', '')}",
            impacto=result.get("impacto", ""),
        )
        supabase.save_classification(classification, storage_path=storage_path)

        session[f"hybrid_detail_{classification.id}"] = {
            "detections": result.get("detections", []),
            "mode": result.get("mode"),
            "detection_count": result.get("detection_count", 0),
            "uncertain": result.get("uncertain", False),
            "mock": result.get("mock", False),
        }

        return redirect(url_for("hybrid.result", classification_id=classification.id))
    except (ValueError, FileNotFoundError) as exc:
        flash(str(exc), "error")
        return redirect(url_for("hybrid.upload_page"))
    except RuntimeError as exc:
        flash(str(exc), "error")
        return redirect(url_for("hybrid.upload_page"))
    except Exception:
        flash("No se pudo analizar la imagen. Prueba con otra foto.", "error")
        return redirect(url_for("hybrid.upload_page"))


@hybrid_bp.route("/result/<classification_id>")
@login_required
def result(classification_id):
    supabase = current_app.extensions["supabase"]
    item = supabase.get_classification_by_id(str(current_user.id), classification_id)
    if not item:
        flash("Resultado no encontrado.", "error")
        return redirect(url_for("hybrid.upload_page"))

    storage, _ = _storage_and_images()
    image_url = storage.resolve_url(item.imagen)
    conf_pct = round(item.confianza * 100, 1)
    detail = session.pop(f"hybrid_detail_{classification_id}", None) or {}

    return render_template(
        "hybrid/results.html",
        item=item,
        image_url=image_url,
        conf_pct=conf_pct,
        detections=detail.get("detections", []),
        mode=detail.get("mode", "hybrid"),
        detection_count=detail.get("detection_count", 0),
        uncertain=detail.get("uncertain", False),
        is_mock=detail.get("mock", False),
    )
