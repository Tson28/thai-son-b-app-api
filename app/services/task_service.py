from datetime import date

from fastapi import HTTPException, status

from app.models.project import Project
from app.models.task import Task, TaskPriority, TaskStatus
from app.repositories.project_repository import ProjectRepository
from app.repositories.task_repository import TaskRepository
from app.repositories.user_repository import UserRepository
from app.repositories.workspace_repository import WorkspaceRepository
from app.schemas.task import TaskCreateRequest, TaskUpdateRequest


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

        return await self.task_repository.create(
            project_id=project_id,
            title=payload.title,
            description=payload.description,
            status=status,
            priority=priority,
            assignee_id=payload.assignee_id,
            due_date=payload.due_date.isoformat() if payload.due_date else None,
        )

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

        return await self.task_repository.update(
            task,
            title=payload.title,
            description=payload.description,
            status=status,
            priority=priority,
            assignee_id=payload.assignee_id,
            due_date=payload.due_date.isoformat() if payload.due_date else None,
        )

    async def delete_task(self, task_id: int, user_id: int) -> None:
        task = await self.task_repository.get_by_id(task_id)
        if not task:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
        if not await self._can_access(task.project.workspace, user_id):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only workspace members can delete tasks")
        await self.task_repository.delete(task)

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
        return TaskListResult(items=items, total_items=total_items, page=page, limit=limit)

    async def _can_access(self, workspace, user_id: int) -> bool:
        if workspace.owner_id == user_id:
            return True
        member = await self.workspace_repository.get_member(workspace.id, user_id)
        return member is not None
