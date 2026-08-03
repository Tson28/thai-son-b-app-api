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


def test_task_crud_and_updates(client: TestClient):
    owner = client.post(
        "/api/v1/auth/register",
        json={"email": "owner@example.com", "password": "StrongPass123!"},
    )
    assert owner.status_code == 201, owner.text
    owner_headers = {"Authorization": f"Bearer {owner.json()['access_token']}"}

    workspace = client.post(
        "/api/v1/workspaces",
        headers=owner_headers,
        json={"name": "Alpha", "description": "Workspace"},
    )
    assert workspace.status_code == 201, workspace.text
    workspace_id = workspace.json()["id"]

    project = client.post(
        f"/api/v1/workspaces/{workspace_id}/projects",
        headers=owner_headers,
        json={"name": "Website", "description": "Launch website"},
    )
    assert project.status_code == 201, project.text
    project_id = project.json()["id"]

    create_response = client.post(
        f"/api/v1/projects/{project_id}/tasks",
        headers=owner_headers,
        json={"title": "Design homepage", "description": "Create the layout", "status": "TODO", "priority": "MEDIUM"},
    )
    assert create_response.status_code == 201, create_response.text
    task_id = create_response.json()["id"]

    get_response = client.get(f"/api/v1/tasks/{task_id}", headers=owner_headers)
    assert get_response.status_code == 200, get_response.text

    update_response = client.patch(
        f"/api/v1/tasks/{task_id}",
        headers=owner_headers,
        json={"title": "Design homepage v2"},
    )
    assert update_response.status_code == 200, update_response.text

    assign_response = client.patch(
        f"/api/v1/tasks/{task_id}",
        headers=owner_headers,
        json={"assignee_id": 1},
    )
    assert assign_response.status_code == 200, assign_response.text

    status_response = client.patch(
        f"/api/v1/tasks/{task_id}",
        headers=owner_headers,
        json={"status": "IN_PROGRESS"},
    )
    assert status_response.status_code == 200, status_response.text

    priority_response = client.patch(
        f"/api/v1/tasks/{task_id}",
        headers=owner_headers,
        json={"priority": "HIGH"},
    )
    assert priority_response.status_code == 200, priority_response.text

    due_date_response = client.patch(
        f"/api/v1/tasks/{task_id}",
        headers=owner_headers,
        json={"due_date": "2026-12-31"},
    )
    assert due_date_response.status_code == 200, due_date_response.text

    delete_response = client.delete(f"/api/v1/tasks/{task_id}", headers=owner_headers)
    assert delete_response.status_code == 200, delete_response.text
