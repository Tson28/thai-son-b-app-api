from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.project import Project
from app.models.workspace import Workspace


class ProjectRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, *, workspace_id: int, name: str, description: str | None) -> Project:
        project = Project(workspace_id=workspace_id, name=name, description=description)
        self.session.add(project)
        await self.session.commit()
        await self.session.refresh(project)
        return project

    async def get_by_id(self, project_id: int) -> Optional[Project]:
        result = await self.session.execute(
            select(Project).options(selectinload(Project.workspace)).where(Project.id == project_id)
        )
        return result.scalar_one_or_none()

    async def update(self, project: Project, *, name: str | None = None, description: str | None = None) -> Project:
        if name is not None:
            project.name = name
        if description is not None:
            project.description = description
        await self.session.commit()
        await self.session.refresh(project)
        return project

    async def archive(self, project: Project) -> Project:
        project.is_archived = True
        await self.session.commit()
        await self.session.refresh(project)
        return project

    async def delete(self, project: Project) -> None:
        await self.session.delete(project)
        await self.session.commit()
