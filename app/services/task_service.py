from datetime import date, datetime
from typing import Any

from fastapi import HTTPException, status

from app.core.redis_client import RedisCache
from app.models.project import Project
from app.models.task import Task, TaskPriority, TaskStatus
from app.repositories.project_repository import ProjectRepository
from app.repositories.task_repository import TaskRepository
from app.repositories.user_repository import UserRepository
from app.repositories.workspace_repository import WorkspaceRepository
from app.schemas.task import TaskCreateRequest, TaskUpdateRequest
from app.services.email_service import EmailService


class TaskListResult:
    def __init__(self, items: list[Task], total_items: int, page: int, limit: int):
        self.items = items
        self.total_items = total_items
        self.page = page
        self.limit = limit


class TaskService:
    def __init__(self, task_repository: TaskRepository, project_repository: ProjectRepository, workspace_repository: WorkspaceRepository, user_repository: UserRepository):
        self.task_repository = task_repository
        self.project_repository = project_repository
        self.workspace_repository = workspace_repository
        self.user_repository = user_repository
        self.email_service = EmailService()

    async def create_task(self, project_id: int, user_id: int, payload: TaskCreateRequest) -> Task:
        project = await self.project_repository.get_by_id(project_id)
        if not project:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
        if not await self._can_access(project.workspace, user_id):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only workspace members can create tasks")

        valid_statuses = {member.value for member in TaskStatus}
        valid_priorities = {member.value for member in TaskPriority}
        status = payload.status.upper() if payload.status else TaskStatus.TODO.value
        priority = payload.priority.upper() if payload.priority else TaskPriority.MEDIUM.value

        if status not in valid_statuses:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid status")
        if priority not in valid_priorities:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid priority")

        task = await self.task_repository.create(
            project_id=project_id,
            title=payload.title,
            description=payload.description,
            status=status,
            priority=priority,
            assignee_id=payload.assignee_id,
            due_date=payload.due_date.isoformat() if payload.due_date else None,
        )
        await self._invalidate_project_task_cache(project_id)
        return task

    async def get_task(self, task_id: int, user_id: int) -> Task:
        task = await self.task_repository.get_by_id(task_id)
        if not task:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
        if not await self._can_access(task.project.workspace, user_id):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only workspace members can view tasks")
        return task

    async def update_task(self, task_id: int, user_id: int, payload: TaskUpdateRequest) -> Task:
        task = await self.task_repository.get_by_id(task_id)
        if not task:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
        if not await self._can_access(task.project.workspace, user_id):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only workspace members can update tasks")

        valid_statuses = {member.value for member in TaskStatus}
        valid_priorities = {member.value for member in TaskPriority}
        status = payload.status.upper() if payload.status else None
        priority = payload.priority.upper() if payload.priority else None

        if status is not None and status not in valid_statuses:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid status")
        if priority is not None and priority not in valid_priorities:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid priority")

        updated_task = await self.task_repository.update(
            task,
            title=payload.title,
            description=payload.description,
            status=status,
            priority=priority,
            assignee_id=payload.assignee_id,
            due_date=payload.due_date.isoformat() if payload.due_date else None,
        )
        await self._invalidate_project_task_cache(task.project_id)
        return updated_task

    async def queue_assignment_notification(self, task: Task, user_id: int, background_tasks: Any) -> None:
        if task.assignee_id is None:
            return
        assignee = await self.user_repository.get_by_id(task.assignee_id)
        if assignee is None:
            return
        self.email_service.schedule_task_assignment_email(
            background_tasks,
            assignee.email,
            task.title,
            getattr(task.project, "name", None),
        )

    async def delete_task(self, task_id: int, user_id: int) -> None:
        task = await self.task_repository.get_by_id(task_id)
        if not task:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
        if not await self._can_access(task.project.workspace, user_id):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only workspace members can delete tasks")
        await self.task_repository.delete(task)
        await self._invalidate_project_task_cache(task.project_id)

    async def list_tasks(self, project_id: int, user_id: int, *, status: str | None = None, priority: str | None = None, assignee_id: int | None = None, search: str | None = None, sort: str | None = None, page: int = 1, limit: int = 10) -> TaskListResult:
        project = await self.project_repository.get_by_id(project_id)
        if not project:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
        if not await self._can_access(project.workspace, user_id):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not allowed")

        if page < 1:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="page must be >= 1")
        if limit < 1:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="limit must be >= 1")

        valid_statuses = {member.value for member in TaskStatus}
        valid_priorities = {member.value for member in TaskPriority}
        if status is not None and status.upper() not in valid_statuses:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid status")
        if priority is not None and priority.upper() not in valid_priorities:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid priority")

        status_value = status.upper() if status else None
        priority_value = priority.upper() if priority else None
        sort_value = sort.lower() if sort else None

        cache_key = self._build_cache_key(project_id, status_value, priority_value, assignee_id, search, sort_value, page, limit)
        cached_payload = await RedisCache.get(cache_key)
        if cached_payload is not None:
            cached_items = [self._deserialize_task(item) for item in cached_payload.get("items", [])]
            return TaskListResult(items=cached_items, total_items=int(cached_payload.get("total_items", 0)), page=page, limit=limit)

        items, total_items = await self.task_repository.list_by_project(
            project_id=project_id,
            status=status_value,
            priority=priority_value,
            assignee_id=assignee_id,
            search=search,
            sort=sort_value,
            page=page,
            limit=limit,
        )
        payload = {"items": [self._serialize_task(task) for task in items], "total_items": total_items}
        await RedisCache.set(cache_key, payload, ttl_seconds=300)
        return TaskListResult(items=items, total_items=total_items, page=page, limit=limit)

    async def _invalidate_project_task_cache(self, project_id: int) -> None:
        await RedisCache.delete_pattern(f"task-list:{project_id}:*")

    def _serialize_task(self, task: Task) -> dict[str, Any]:
        return {
            "id": task.id,
            "project_id": task.project_id,
            "title": task.title,
            "description": task.description,
            "status": task.status,
            "priority": task.priority,
            "assignee_id": task.assignee_id,
            "due_date": task.due_date.isoformat() if task.due_date else None,
            "created_at": task.created_at.isoformat() if getattr(task, "created_at", None) else None,
            "updated_at": task.updated_at.isoformat() if getattr(task, "updated_at", None) else None,
        }

    def _deserialize_task(self, payload: dict[str, Any]) -> Task:
        return Task(
            id=payload.get("id"),
            project_id=payload.get("project_id"),
            title=payload.get("title", ""),
            description=payload.get("description"),
            status=payload.get("status", TaskStatus.TODO.value),
            priority=payload.get("priority", TaskPriority.MEDIUM.value),
            assignee_id=payload.get("assignee_id"),
            due_date=date.fromisoformat(payload["due_date"]) if payload.get("due_date") else None,
            created_at=datetime.fromisoformat(payload["created_at"]) if payload.get("created_at") else datetime.utcnow(),
            updated_at=datetime.fromisoformat(payload["updated_at"]) if payload.get("updated_at") else datetime.utcnow(),
        )

    def _build_cache_key(self, project_id: int, status: str | None, priority: str | None, assignee_id: int | None, search: str | None, sort: str | None, page: int, limit: int) -> str:
        return f"task-list:{project_id}:{status or 'all'}:{priority or 'all'}:{assignee_id if assignee_id is not None else 'all'}:{search or 'all'}:{sort or 'default'}:{page}:{limit}"

    async def _can_access(self, workspace, user_id: int) -> bool:
        if workspace.owner_id == user_id:
            return True
        member = await self.workspace_repository.get_member(workspace.id, user_id)
        return member is not None
