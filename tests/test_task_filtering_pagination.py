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


def test_task_filtering_and_pagination(client: TestClient):
    owner = client.post(
        "/api/v1/auth/register",
        json={"email": "filter-owner@example.com", "password": "StrongPass123!"},
    )
    assert owner.status_code == 201, owner.text
    owner_token = owner.json()["access_token"]
    owner_headers = {"Authorization": f"Bearer {owner_token}"}

    workspace_response = client.post(
        "/api/v1/workspaces",
        headers=owner_headers,
        json={"name": "Filter Workspace", "description": "Workspace for filtering"},
    )
    assert workspace_response.status_code == 201, workspace_response.text
    workspace_id = workspace_response.json()["id"]

    project_response = client.post(
        f"/api/v1/workspaces/{workspace_id}/projects",
        headers=owner_headers,
        json={"name": "Filter Project", "description": "Project for filtering"},
    )
    assert project_response.status_code == 201, project_response.text
    project_id = project_response.json()["id"]

    for i in range(3):
        create_task_response = client.post(
            f"/api/v1/projects/{project_id}/tasks",
            headers=owner_headers,
            json={"title": f"Task {i}", "status": "TODO" if i % 2 == 0 else "DONE", "priority": "HIGH" if i == 0 else "LOW"},
        )
        assert create_task_response.status_code == 201, create_task_response.text

    response = client.get(
        f"/api/v1/projects/{project_id}/tasks?status=TODO&priority=HIGH&search=Task&page=1&limit=2",
        headers=owner_headers,
    )
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["meta"]["page"] == 1
    assert payload["meta"]["limit"] == 2
    assert payload["meta"]["total_items"] >= 1
    assert isinstance(payload["items"], list)
