from fastapi import HTTPException, status

from app.models.workspace import Workspace, WorkspaceMember, WorkspaceRole
from app.repositories.user_repository import UserRepository
from app.repositories.workspace_repository import WorkspaceRepository
from app.schemas.workspace import WorkspaceCreateRequest, WorkspaceInviteRequest, WorkspaceUpdateRequest


class WorkspaceService:
    def __init__(self, workspace_repository: WorkspaceRepository, user_repository: UserRepository):
        self.workspace_repository = workspace_repository
        self.user_repository = user_repository

    async def create_workspace(self, user_id: int, payload: WorkspaceCreateRequest) -> Workspace:
        return await self.workspace_repository.create(
            name=payload.name,
            description=payload.description,
            owner_id=user_id,
        )

    async def get_workspace(self, workspace_id: int, user_id: int) -> Workspace:
        workspace = await self.workspace_repository.get_by_id(workspace_id)
        if not workspace:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workspace not found")
        if not await self._can_access(workspace, user_id):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not allowed")
        return workspace

    async def update_workspace(self, workspace_id: int, user_id: int, payload: WorkspaceUpdateRequest) -> Workspace:
        workspace = await self.workspace_repository.get_by_id(workspace_id)
        if not workspace:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workspace not found")
        if not await self._can_manage(workspace, user_id):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only owner/admin can update")
        return await self.workspace_repository.update(workspace, name=payload.name, description=payload.description)

    async def delete_workspace(self, workspace_id: int, user_id: int) -> None:
        workspace = await self.workspace_repository.get_by_id(workspace_id)
        if not workspace:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workspace not found")
        if workspace.owner_id != user_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only owner can delete")
        await self.workspace_repository.delete(workspace)

    async def add_member(self, workspace_id: int, current_user_id: int, payload: WorkspaceInviteRequest) -> WorkspaceMember:
        workspace = await self.workspace_repository.get_by_id(workspace_id)
        if not workspace:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workspace not found")
        if not await self._can_manage(workspace, current_user_id):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only owner/admin can invite")

        user = await self.user_repository.get_by_id(payload.user_id)
        if not user:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

        existing_member = await self.workspace_repository.get_member(workspace_id, payload.user_id)
        if existing_member:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="User already a member")

        role = payload.role.upper()
        if role not in {WorkspaceRole.ADMIN.value, WorkspaceRole.EDITOR.value, WorkspaceRole.VIEWER.value}:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid role")
        return await self.workspace_repository.add_member(workspace_id=workspace_id, user_id=payload.user_id, role=role)

    async def remove_member(self, workspace_id: int, target_user_id: int, current_user_id: int) -> None:
        workspace = await self.workspace_repository.get_by_id(workspace_id)
        if not workspace:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workspace not found")
        if workspace.owner_id != current_user_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only owner can remove members")
        member = await self.workspace_repository.get_member(workspace_id, target_user_id)
        if not member:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Member not found")
        if member.user_id == workspace.owner_id:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot remove workspace owner")
        await self.workspace_repository.remove_member(member)

    async def _can_access(self, workspace: Workspace, user_id: int) -> bool:
        if workspace.owner_id == user_id:
            return True
        member = await self.workspace_repository.get_member(workspace.id, user_id)
        return member is not None

    async def _can_manage(self, workspace: Workspace, user_id: int) -> bool:
        if workspace.owner_id == user_id:
            return True
        member = await self.workspace_repository.get_member(workspace.id, user_id)
        if not member:
            return False
        return member.role in {WorkspaceRole.OWNER.value, WorkspaceRole.ADMIN.value}
