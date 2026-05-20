import uuid

from flask import Blueprint, current_app, flash, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required

from app.models.classification import Classification
from app.integrations.supabase.client import SupabaseClients
from app.services.image_service import ImageService
from app.services.storage_service import StorageService

detection_bp = Blueprint("detection", __name__)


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


@detection_bp.route("/")
@login_required
def upload_page():
    return render_template("detection/upload.html")


@detection_bp.route("/upload", methods=["POST"])
@login_required
def upload():
    storage, image_service = _storage_and_images()
    ai_service = current_app.extensions["ai_service"]
    supabase = current_app.extensions["supabase"]

    if "image" not in request.files:
        flash("Selecciona una imagen.", "error")
        return redirect(url_for("detection.upload_page"))

    file = request.files["image"]
    try:
        local_name, imagen_ref, storage_path = storage.save(file, str(current_user.id))
        tensor = image_service.preprocess(local_name)
        result = ai_service.predict_image(tensor)

        display_name = result["category_name"]
        if result.get("uncertain"):
            display_name = f"{display_name} (poca confianza)"

        classification = Classification(
            id=str(uuid.uuid4()),
            user_id=current_user.id,
            imagen=imagen_ref,
            categoria=display_name,
            confianza=result["confidence"],
            recomendacion=result["recommendation"],
            impacto=result["impact"],
        )
        supabase.save_classification(classification, storage_path=storage_path)

        session[f"pred_detail_{classification.id}"] = {
            "top_k": result.get("top_k", []),
            "uncertain": result.get("uncertain", False),
            "mock": result.get("mock", False),
            "category_id": result.get("category_id", ""),
            "resolver_note": result.get("resolver_note"),
        }

        return redirect(
            url_for(
                "detection.result",
                classification_id=classification.id,
            )
        )
    except (ValueError, FileNotFoundError) as exc:
        flash(str(exc), "error")
        return redirect(url_for("detection.upload_page"))
    except Exception:
        flash("No se pudo analizar la imagen. Prueba con otra foto (centrada, buena luz).", "error")
        return redirect(url_for("detection.upload_page"))


@detection_bp.route("/result/<classification_id>")
@login_required
def result(classification_id):
    supabase = current_app.extensions["supabase"]
    item = supabase.get_classification_by_id(str(current_user.id), classification_id)
    if not item:
        flash("Resultado no encontrado.", "error")
        return redirect(url_for("detection.upload_page"))

    storage, _ = _storage_and_images()
    image_url = storage.resolve_url(item.imagen)
    conf_pct = round(item.confianza * 100, 1)
    detail = session.pop(f"pred_detail_{classification_id}", None) or {}

    return render_template(
        "detection/results.html",
        item=item,
        image_url=image_url,
        conf_pct=conf_pct,
        top_k=detail.get("top_k", []),
        uncertain=detail.get("uncertain", conf_pct < 75),
        is_mock=detail.get("mock", False),
        resolver_note=detail.get("resolver_note"),
    )
