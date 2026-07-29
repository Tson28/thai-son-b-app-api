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


def test_user_profile_and_password_flow(client: TestClient):
    register_response = client.post(
        "/api/v1/auth/register",
        json={"email": "user@example.com", "password": "StrongPass123!"},
    )
    assert register_response.status_code == 201, register_response.text
    access_token = register_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {access_token}"}

    profile_response = client.get("/api/v1/users/me", headers=headers)
    assert profile_response.status_code == 200, profile_response.text
    assert profile_response.json()["email"] == "user@example.com"

    update_response = client.patch(
        "/api/v1/users/me",
        headers=headers,
        json={"email": "updated@example.com"},
    )
    assert update_response.status_code == 200, update_response.text
    assert update_response.json()["email"] == "updated@example.com"

    password_response = client.patch(
        "/api/v1/users/change-password",
        headers=headers,
        json={"current_password": "StrongPass123!", "new_password": "NewStrongPass456!"},
    )
    assert password_response.status_code == 200, password_response.text
    assert password_response.json()["detail"] == "Password changed successfully"

    login_response = client.post(
        "/api/v1/auth/login",
        json={"email": "updated@example.com", "password": "NewStrongPass456!"},
    )
    assert login_response.status_code == 200, login_response.text
