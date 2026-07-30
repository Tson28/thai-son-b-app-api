from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.workspace import Workspace, WorkspaceMember, WorkspaceRole


class WorkspaceRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, *, name: str, description: str | None, owner_id: int) -> Workspace:
        workspace = Workspace(name=name, description=description, owner_id=owner_id)
        self.session.add(workspace)
        await self.session.flush()

        member = WorkspaceMember(workspace_id=workspace.id, user_id=owner_id, role=WorkspaceRole.OWNER.value)
        self.session.add(member)
        await self.session.commit()
        await self.session.refresh(workspace)
        return workspace

    async def get_by_id(self, workspace_id: int) -> Optional[Workspace]:
        result = await self.session.execute(
            select(Workspace)
            .options(selectinload(Workspace.members))
            .where(Workspace.id == workspace_id)
        )
        return result.scalar_one_or_none()

    async def update(self, workspace: Workspace, *, name: str | None = None, description: str | None = None) -> Workspace:
        if name is not None:
            workspace.name = name
        if description is not None:
            workspace.description = description
        await self.session.commit()
        await self.session.refresh(workspace)
        return workspace

    async def delete(self, workspace: Workspace) -> None:
        await self.session.delete(workspace)
        await self.session.commit()

    async def get_member(self, workspace_id: int, user_id: int) -> Optional[WorkspaceMember]:
        result = await self.session.execute(
            select(WorkspaceMember).where(
                WorkspaceMember.workspace_id == workspace_id,
                WorkspaceMember.user_id == user_id,
            )
        )
        return result.scalar_one_or_none()

    async def add_member(self, *, workspace_id: int, user_id: int, role: str) -> WorkspaceMember:
        member = WorkspaceMember(workspace_id=workspace_id, user_id=user_id, role=role)
        self.session.add(member)
        await self.session.commit()
        await self.session.refresh(member)
        return member

    async def remove_member(self, member: WorkspaceMember) -> None:
        await self.session.delete(member)
        await self.session.commit()

    async def get_workspace_with_members(self, workspace_id: int) -> Optional[Workspace]:
        result = await self.session.execute(
            select(Workspace)
            .options(selectinload(Workspace.members))
            .where(Workspace.id == workspace_id)
        )
        workspace = result.scalar_one_or_none()
        if workspace:
            await self.session.refresh(workspace)
        return workspace
