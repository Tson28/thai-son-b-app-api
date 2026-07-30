from fastapi import HTTPException, status

from app.models.project import Project
from app.models.workspace import WorkspaceRole
from app.repositories.project_repository import ProjectRepository
from app.repositories.user_repository import UserRepository
from app.repositories.workspace_repository import WorkspaceRepository
from app.schemas.project import ProjectCreateRequest, ProjectUpdateRequest


class ProjectService:
    def __init__(self, project_repository: ProjectRepository, workspace_repository: WorkspaceRepository, user_repository: UserRepository):
        self.project_repository = project_repository
        self.workspace_repository = workspace_repository
        self.user_repository = user_repository

    async def create_project(self, workspace_id: int, user_id: int, payload: ProjectCreateRequest) -> Project:
        workspace = await self.workspace_repository.get_by_id(workspace_id)
        if not workspace:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workspace not found")
        if not await self._can_manage(workspace, user_id):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only owner/admin can create projects")
        return await self.project_repository.create(workspace_id=workspace_id, name=payload.name, description=payload.description)

    async def get_project(self, project_id: int, user_id: int) -> Project:
        project = await self.project_repository.get_by_id(project_id)
        if not project:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
        if not await self._can_access(project.workspace, user_id):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not allowed")
        return project

    async def update_project(self, project_id: int, user_id: int, payload: ProjectUpdateRequest) -> Project:
        project = await self.project_repository.get_by_id(project_id)
        if not project:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
        if project.is_archived:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot update archived project")
        if not await self._can_manage(project.workspace, user_id):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only owner/admin can update projects")
        return await self.project_repository.update(project, name=payload.name, description=payload.description)

    async def archive_project(self, project_id: int, user_id: int) -> Project:
        project = await self.project_repository.get_by_id(project_id)
        if not project:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
        if not await self._can_manage(project.workspace, user_id):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only owner/admin can archive projects")
        return await self.project_repository.archive(project)

    async def delete_project(self, project_id: int, user_id: int) -> None:
        project = await self.project_repository.get_by_id(project_id)
        if not project:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
        if not await self._can_manage(project.workspace, user_id):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only owner/admin can delete projects")
        if project.is_archived:
            await self.project_repository.delete(project)
            return
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only archived projects can be deleted")

    async def _can_access(self, workspace, user_id: int) -> bool:
        if workspace.owner_id == user_id:
            return True
        member = await self.workspace_repository.get_member(workspace.id, user_id)
        return member is not None

    async def _can_manage(self, workspace, user_id: int) -> bool:
        if workspace.owner_id == user_id:
            return True
        member = await self.workspace_repository.get_member(workspace.id, user_id)
        if not member:
            return False
        return member.role in {WorkspaceRole.OWNER.value, WorkspaceRole.ADMIN.value}
