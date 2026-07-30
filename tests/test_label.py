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


def test_label_crud_and_task_assignment_flow(client: TestClient):
    owner = client.post(
        "/api/v1/auth/register",
        json={"email": "label-owner@example.com", "password": "StrongPass123!"},
    )
    assert owner.status_code == 201, owner.text
    owner_token = owner.json()["access_token"]
    owner_headers = {"Authorization": f"Bearer {owner_token}"}

    workspace_response = client.post(
        "/api/v1/workspaces",
        headers=owner_headers,
        json={"name": "Label Workspace", "description": "Workspace for labels"},
    )
    assert workspace_response.status_code == 201, workspace_response.text
    workspace_id = workspace_response.json()["id"]

    project_response = client.post(
        f"/api/v1/workspaces/{workspace_id}/projects",
        headers=owner_headers,
        json={"name": "Label Project", "description": "Project for labels"},
    )
    assert project_response.status_code == 201, project_response.text
    project_id = project_response.json()["id"]

    task_response = client.post(
        f"/api/v1/projects/{project_id}/tasks",
        headers=owner_headers,
        json={"title": "Implement labels", "description": "Add label support"},
    )
    assert task_response.status_code == 201, task_response.text
    task_id = task_response.json()["id"]

    create_label_response = client.post(
        f"/api/v1/projects/{project_id}/labels",
        headers=owner_headers,
        json={"name": "Bug", "color": "#ff0000"},
    )
    assert create_label_response.status_code == 201, create_label_response.text
    label_id = create_label_response.json()["id"]

    list_labels_response = client.get(f"/api/v1/projects/{project_id}/labels", headers=owner_headers)
    assert list_labels_response.status_code == 200, list_labels_response.text
    assert len(list_labels_response.json()) == 1

    update_label_response = client.patch(
        f"/api/v1/labels/{label_id}",
        headers=owner_headers,
        json={"name": "Urgent", "color": "#00ff00"},
    )
    assert update_label_response.status_code == 200, update_label_response.text
    assert update_label_response.json()["name"] == "Urgent"

    attach_response = client.post(
        f"/api/v1/tasks/{task_id}/labels/{label_id}",
        headers=owner_headers,
    )
    assert attach_response.status_code == 200, attach_response.text

    detach_response = client.delete(
        f"/api/v1/tasks/{task_id}/labels/{label_id}",
        headers=owner_headers,
    )
    assert detach_response.status_code == 200, detach_response.text

    delete_label_response = client.delete(f"/api/v1/labels/{label_id}", headers=owner_headers)
    assert delete_label_response.status_code == 200, delete_label_response.text
