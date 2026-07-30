from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.label import Label
from app.models.task import Task


class LabelRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, *, project_id: int, name: str, color: str | None) -> Label:
        label = Label(project_id=project_id, name=name, color=color)
        self.session.add(label)
        await self.session.commit()
        await self.session.refresh(label)
        return label

    async def get_by_id(self, label_id: int) -> Optional[Label]:
        result = await self.session.execute(
            select(Label)
            .options(selectinload(Label.project))
            .where(Label.id == label_id)
        )
        return result.scalar_one_or_none()

    async def list_by_project(self, project_id: int) -> list[Label]:
        result = await self.session.execute(select(Label).where(Label.project_id == project_id))
        return list(result.scalars().all())

    async def update(self, label: Label, *, name: str | None = None, color: str | None = None) -> Label:
        if name is not None:
            label.name = name
        if color is not None:
            label.color = color
        await self.session.commit()
        await self.session.refresh(label)
        return label

    async def delete(self, label: Label) -> None:
        await self.session.delete(label)
        await self.session.commit()

    async def attach_to_task(self, task: Task, label: Label) -> None:
        if label not in task.labels:
            task.labels.append(label)
            await self.session.commit()

    async def detach_from_task(self, task: Task, label: Label) -> None:
        if label in task.labels:
            task.labels.remove(label)
            await self.session.commit()
