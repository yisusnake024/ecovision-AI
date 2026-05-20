import base64

import cv2
import numpy as np
import pytest

from app.ia.preprocess import preprocess_bgr_frame
from app.utils.frame_codec import decode_data_url_to_bgr
from app.utils.throttle import SaveThrottle


def test_preprocess_bgr_frame_shape():
    bgr = np.zeros((480, 640, 3), dtype=np.uint8)
    tensor = preprocess_bgr_frame(bgr)
    assert tensor.shape == (224, 224, 3)
    assert tensor.max() <= 1.0


def test_decode_data_url():
    bgr = np.full((100, 100, 3), (0, 128, 255), dtype=np.uint8)
    ok, buf = cv2.imencode(".jpg", bgr)
    assert ok
    b64 = base64.b64encode(buf.tobytes()).decode("ascii")
    url = f"data:image/jpeg;base64,{b64}"
    out = decode_data_url_to_bgr(url)
    assert out.shape[0] == 100


def test_save_throttle():
    t = SaveThrottle(min_interval_sec=10, stable_frames=2)
    assert not t.should_save("u1", "plastico", 0.8, 0.6)
    assert t.should_save("u1", "plastico", 0.8, 0.6)
    assert not t.should_save("u1", "plastico", 0.8, 0.6)


@pytest.fixture
def client():
    from app import create_app

    app = create_app("testing")
    with app.test_client() as c:
        yield c


def test_realtime_predict_api(client):
    client.post(
        "/register",
        data={
            "nombre": "Live",
            "email": "live@test.com",
            "password": "secret123",
            "confirm": "secret123",
        },
        follow_redirects=True,
    )
    client.post(
        "/login",
        data={"email": "live@test.com", "password": "secret123"},
        follow_redirects=True,
    )

    bgr = np.zeros((224, 224, 3), dtype=np.uint8)
    ok, buf = cv2.imencode(".jpg", bgr)
    b64 = base64.b64encode(buf.tobytes()).decode("ascii")

    res = client.post(
        "/realtime/api/predict",
        json={"frame": f"data:image/jpeg;base64,{b64}", "save": False},
        content_type="application/json",
    )
    assert res.status_code == 200
    data = res.get_json()
    assert "categoria" in data
    assert "confianza" in data
