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


def test_workspace_crud_and_member_management(client: TestClient):
    owner = client.post(
        "/api/v1/auth/register",
        json={"email": "owner@example.com", "password": "StrongPass123!"},
    )
    assert owner.status_code == 201, owner.text
    owner_token = owner.json()["access_token"]
    owner_headers = {"Authorization": f"Bearer {owner_token}"}

    member = client.post(
        "/api/v1/auth/register",
        json={"email": "member@example.com", "password": "StrongPass123!"},
    )
    assert member.status_code == 201, member.text

    create_response = client.post(
        "/api/v1/workspaces",
        headers=owner_headers,
        json={"name": "Alpha", "description": "First workspace"},
    )
    assert create_response.status_code == 201, create_response.text
    workspace = create_response.json()
    workspace_id = workspace["id"]

    invite_response = client.post(
        f"/api/v1/workspaces/{workspace_id}/members",
        headers=owner_headers,
        json={"user_id": 2, "role": "VIEWER"},
    )
    assert invite_response.status_code == 201, invite_response.text

    members_response = client.get(f"/api/v1/workspaces/{workspace_id}", headers=owner_headers)
    assert members_response.status_code == 200, members_response.text
    assert len(members_response.json()["members"]) >= 1

    remove_response = client.delete(
        f"/api/v1/workspaces/{workspace_id}/members/2",
        headers=owner_headers,
    )
    assert remove_response.status_code == 200, remove_response.text

    update_response = client.patch(
        f"/api/v1/workspaces/{workspace_id}",
        headers=owner_headers,
        json={"name": "Alpha Updated"},
    )
    assert update_response.status_code == 200, update_response.text
    assert update_response.json()["name"] == "Alpha Updated"

    delete_response = client.delete(f"/api/v1/workspaces/{workspace_id}", headers=owner_headers)
    assert delete_response.status_code == 200, delete_response.text
