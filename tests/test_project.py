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


def test_project_crud_and_archive_flow(client: TestClient):
    owner = client.post(
        "/api/v1/auth/register",
        json={"email": "owner@example.com", "password": "StrongPass123!"},
    )
    assert owner.status_code == 201, owner.text
    owner_token = owner.json()["access_token"]
    owner_headers = {"Authorization": f"Bearer {owner_token}"}

    workspace_response = client.post(
        "/api/v1/workspaces",
        headers=owner_headers,
        json={"name": "Alpha", "description": "Workspace"},
    )
    assert workspace_response.status_code == 201, workspace_response.text
    workspace_id = workspace_response.json()["id"]

    create_response = client.post(
        f"/api/v1/workspaces/{workspace_id}/projects",
        headers=owner_headers,
        json={"name": "Website", "description": "Launch website"},
    )
    assert create_response.status_code == 201, create_response.text
    project = create_response.json()
    project_id = project["id"]

    get_response = client.get(f"/api/v1/projects/{project_id}", headers=owner_headers)
    assert get_response.status_code == 200, get_response.text

    update_response = client.patch(
        f"/api/v1/projects/{project_id}",
        headers=owner_headers,
        json={"name": "Website v2"},
    )
    assert update_response.status_code == 200, update_response.text
    assert update_response.json()["name"] == "Website v2"

    archive_response = client.patch(f"/api/v1/projects/{project_id}/archive", headers=owner_headers)
    assert archive_response.status_code == 200, archive_response.text
    assert archive_response.json()["is_archived"] is True

    blocked_update = client.patch(
        f"/api/v1/projects/{project_id}",
        headers=owner_headers,
        json={"name": "Blocked"},
    )
    assert blocked_update.status_code == 400, blocked_update.text

    delete_response = client.delete(f"/api/v1/projects/{project_id}", headers=owner_headers)
    assert delete_response.status_code == 200, delete_response.text
