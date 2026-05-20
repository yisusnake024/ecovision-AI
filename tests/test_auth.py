import pytest

from app import create_app


@pytest.fixture
def client():
    app = create_app("testing")
    with app.test_client() as client:
        yield client


def test_register_and_login(client):
    rv = client.post(
        "/register",
        data={
            "nombre": "Test User",
            "email": "test@ecovision.local",
            "password": "secret123",
            "confirm": "secret123",
        },
        follow_redirects=True,
    )
    assert rv.status_code == 200

    rv = client.get("/dashboard", follow_redirects=True)
    assert rv.status_code == 200
