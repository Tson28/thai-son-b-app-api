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


def test_task_list_cache_is_invalidated_after_update(client: TestClient):
    owner = client.post(
        "/api/v1/auth/register",
        json={"email": "redis-invalidator@example.com", "password": "StrongPass123!"},
    )
    assert owner.status_code == 201, owner.text
    token = owner.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    workspace = client.post(
        "/api/v1/workspaces",
        headers=headers,
        json={"name": "Redis Cache Workspace", "description": "Workspace for cache invalidation"},
    )
    assert workspace.status_code == 201, workspace.text

    project = client.post(
        f"/api/v1/workspaces/{workspace.json()['id']}/projects",
        headers=headers,
        json={"name": "Redis Cache Project", "description": "Project for cache invalidation"},
    )
    assert project.status_code == 201, project.text

    task = client.post(
        f"/api/v1/projects/{project.json()['id']}/tasks",
        headers=headers,
        json={"title": "Old title", "description": "Before invalidation"},
    )
    assert task.status_code == 201, task.text

    first_response = client.get(
        f"/api/v1/projects/{project.json()['id']}/tasks?page=1&limit=10",
        headers=headers,
    )
    assert first_response.status_code == 200, first_response.text
    assert any(item["title"] == "Old title" for item in first_response.json()["items"])

    update_response = client.patch(
        f"/api/v1/tasks/{task.json()['id']}",
        headers=headers,
        json={"title": "New title"},
    )
    assert update_response.status_code == 200, update_response.text

    second_response = client.get(
        f"/api/v1/projects/{project.json()['id']}/tasks?page=1&limit=10",
        headers=headers,
    )
    assert second_response.status_code == 200, second_response.text
    assert any(item["title"] == "New title" for item in second_response.json()["items"])
