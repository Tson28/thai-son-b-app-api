import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client(tmp_path: Path):
    db_path = tmp_path / "test_app.db"
    os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{db_path}"
    os.environ["JWT_SECRET_KEY"] = "test-secret-key"

    from app.main import app

    with TestClient(app) as test_client:
        yield test_client


def test_register_login_refresh_and_logout(client: TestClient):
    register_payload = {"email": "user@example.com", "password": "StrongPass123!"}

    response = client.post("/api/v1/auth/register", json=register_payload)
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["user"]["email"] == register_payload["email"]
    assert "access_token" in body
    assert "refresh_token" in body

    login_payload = {"email": register_payload["email"], "password": register_payload["password"]}
    login_response = client.post("/api/v1/auth/login", json=login_payload)
    assert login_response.status_code == 200, login_response.text
    tokens = login_response.json()

    refresh_response = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )
    assert refresh_response.status_code == 200, refresh_response.text
    refreshed = refresh_response.json()
    assert refreshed["access_token"]
    assert refreshed["refresh_token"]

    logout_response = client.post(
        "/api/v1/auth/logout",
        json={"refresh_token": refreshed["refresh_token"]},
    )
    assert logout_response.status_code == 200, logout_response.text
    assert logout_response.json()["detail"] == "Logged out successfully"
