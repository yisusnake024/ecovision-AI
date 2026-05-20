import io

import pytest
from PIL import Image

from app import create_app


@pytest.fixture
def auth_client():
    app = create_app("testing")
    with app.test_client() as client:
        client.post(
            "/register",
            data={
                "nombre": "Detector",
                "email": "detect@ecovision.local",
                "password": "secret123",
                "confirm": "secret123",
            },
        )
        yield client


def test_detect_page_requires_auth():
    app = create_app("testing")
    with app.test_client() as client:
        rv = client.get("/detect/", follow_redirects=True)
        assert rv.status_code == 200
        assert b"login" in rv.data.lower() or "Iniciar".encode() in rv.data


def test_upload_image(auth_client):
    img = Image.new("RGB", (100, 100), color=(0, 128, 0))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    rv = auth_client.post(
        "/detect/upload",
        data={"image": (buf, "test.png")},
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert rv.status_code == 200
