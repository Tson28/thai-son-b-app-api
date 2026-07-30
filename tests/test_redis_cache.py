import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client(tmp_path: Path):
    db_path = tmp_path / "test_app.db"
    os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{db_path}"
    os.environ["JWT_SECRET_KEY"] = "test-secret-key"
    os.environ["REDIS_URL"] = "redis://localhost:6379/0"

    from app.main import app

    with TestClient(app) as test_client:
        yield test_client


def test_task_list_uses_cache_path(client: TestClient):
    owner = client.post(
        "/api/v1/auth/register",
        json={"email": "redis-owner@example.com", "password": "StrongPass123!"},
    )
    assert owner.status_code == 201, owner.text
    token = owner.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    workspace = client.post(
        "/api/v1/workspaces",
        headers=headers,
        json={"name": "Redis Workspace", "description": "Workspace for redis"},
    )
    assert workspace.status_code == 201, workspace.text
    project = client.post(
        f"/api/v1/workspaces/{workspace.json()['id']}/projects",
        headers=headers,
        json={"name": "Redis Project", "description": "Project for redis"},
    )
    assert project.status_code == 201, project.text

    task = client.post(
        f"/api/v1/projects/{project.json()['id']}/tasks",
        headers=headers,
        json={"title": "Redis task", "description": "Cached task"},
    )
    assert task.status_code == 201, task.text

    response = client.get(
        f"/api/v1/projects/{project.json()['id']}/tasks?page=1&limit=10",
        headers=headers,
    )
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["meta"]["total_items"] >= 1
