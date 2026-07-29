from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.project import Project
from app.models.task import Task
from app.models.workspace import Workspace


class TaskRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, *, project_id: int, title: str, description: str | None, status: str, priority: str, assignee_id: int | None, due_date: str | None) -> Task:
        task = Task(
            project_id=project_id,
            title=title,
            description=description,
            status=status,
            priority=priority,
            assignee_id=assignee_id,
            due_date=None if due_date is None else __import__('datetime').date.fromisoformat(due_date),
        )
        self.session.add(task)
        await self.session.commit()
        await self.session.refresh(task)
        return task

    async def get_by_id(self, task_id: int) -> Optional[Task]:
        result = await self.session.execute(
            select(Task)
            .options(selectinload(Task.project).selectinload(Project.workspace))
            .where(Task.id == task_id)
        )
        return result.scalar_one_or_none()

    async def update(self, task: Task, *, title: str | None = None, description: str | None = None, status: str | None = None, priority: str | None = None, assignee_id: int | None = None, due_date: str | None = None) -> Task:
        if title is not None:
            task.title = title
        if description is not None:
            task.description = description
        if status is not None:
            task.status = status
        if priority is not None:
            task.priority = priority
        if assignee_id is not None:
            task.assignee_id = assignee_id
        if due_date is not None:
            task.due_date = __import__('datetime').date.fromisoformat(due_date)
        await self.session.commit()
        await self.session.refresh(task)
        return task

    async def delete(self, task: Task) -> None:
        await self.session.delete(task)
        await self.session.commit()
