"""Tests del pipeline híbrido YOLO + Keras."""
import base64

import cv2
import numpy as np
import pytest

from app.ia.cv.crops import crop_bbox, normalize_bbox
from app.ia.hybrid.pipeline import HybridPipeline
from app.ia.yolo.detector import YOLODetector


def test_normalize_bbox():
    norm = normalize_bbox((10, 20, 110, 120), 200, 200)
    assert norm["x"] == pytest.approx(0.05)
    assert norm["w"] == pytest.approx(0.5)


def test_crop_bbox():
    bgr = np.random.randint(0, 255, (100, 100, 3), dtype=np.uint8)
    crop = crop_bbox(bgr, (10, 10, 50, 50))
    assert crop.shape[0] > 0 and crop.shape[1] > 0


def test_hybrid_pipeline_keras_fallback():
    from app.services.ai_service import AIService

    ai = AIService("ai_models/modelo_residuos.keras", 0.75)
    yolo = YOLODetector("ai_models/yolov8n.pt", enabled=False)
    pipeline = HybridPipeline(ai, yolo, fallback_full_frame=True)
    bgr = np.zeros((240, 320, 3), dtype=np.uint8)
    result = pipeline.process_bgr(bgr, use_yolo=False)
    assert result["mode"] in ("keras_only", "keras_fallback")
    assert "categoria" in result
    assert result["detection_count"] >= 1


@pytest.fixture
def client():
    from app import create_app

    app = create_app("testing")
    with app.test_client() as c:
        yield c


def test_hybrid_predict_api(client):
    client.post(
        "/register",
        data={
            "nombre": "Hybrid",
            "email": "hybrid@test.com",
            "password": "secret123",
            "confirm": "secret123",
        },
        follow_redirects=True,
    )
    client.post(
        "/login",
        data={"email": "hybrid@test.com", "password": "secret123"},
        follow_redirects=True,
    )

    bgr = np.zeros((224, 224, 3), dtype=np.uint8)
    ok, buf = cv2.imencode(".jpg", bgr)
    b64 = base64.b64encode(buf.tobytes()).decode("ascii")

    res = client.post(
        "/hybrid/api/predict",
        json={"frame": f"data:image/jpeg;base64,{b64}", "save": False},
        content_type="application/json",
    )
    assert res.status_code == 200
    data = res.get_json()
    assert "detections" in data
    assert "mode" in data
    assert "categoria" in data


def test_hybrid_status_api(client):
    client.post(
        "/register",
        data={
            "nombre": "H2",
            "email": "h2@test.com",
            "password": "secret123",
            "confirm": "secret123",
        },
        follow_redirects=True,
    )
    client.post(
        "/login",
        data={"email": "h2@test.com", "password": "secret123"},
        follow_redirects=True,
    )
    res = client.get("/hybrid/api/status")
    assert res.status_code == 200
    data = res.get_json()
    assert data["mode"] == "hybrid"
