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


def test_comment_crud_flow(client: TestClient):
    owner = client.post(
        "/api/v1/auth/register",
        json={"email": "comment-owner@example.com", "password": "StrongPass123!"},
    )
    assert owner.status_code == 201, owner.text
    owner_token = owner.json()["access_token"]
    owner_headers = {"Authorization": f"Bearer {owner_token}"}

    workspace_response = client.post(
        "/api/v1/workspaces",
        headers=owner_headers,
        json={"name": "Comment Workspace", "description": "Workspace for comments"},
    )
    assert workspace_response.status_code == 201, workspace_response.text
    workspace_id = workspace_response.json()["id"]

    project_response = client.post(
        f"/api/v1/workspaces/{workspace_id}/projects",
        headers=owner_headers,
        json={"name": "Comment Project", "description": "Project for comments"},
    )
    assert project_response.status_code == 201, project_response.text
    project_id = project_response.json()["id"]

    task_response = client.post(
        f"/api/v1/projects/{project_id}/tasks",
        headers=owner_headers,
        json={"title": "Comment task", "description": "Add comment support"},
    )
    assert task_response.status_code == 201, task_response.text
    task_id = task_response.json()["id"]

    create_comment_response = client.post(
        f"/api/v1/tasks/{task_id}/comments",
        headers=owner_headers,
        json={"content": "Great progress"},
    )
    assert create_comment_response.status_code == 201, create_comment_response.text
    comment_id = create_comment_response.json()["id"]

    list_comments_response = client.get(f"/api/v1/tasks/{task_id}/comments", headers=owner_headers)
    assert list_comments_response.status_code == 200, list_comments_response.text
    assert len(list_comments_response.json()) == 1

    delete_comment_response = client.delete(f"/api/v1/comments/{comment_id}", headers=owner_headers)
    assert delete_comment_response.status_code == 200, delete_comment_response.text
