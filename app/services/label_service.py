from fastapi import HTTPException, status

from app.models.label import Label
from app.models.workspace import WorkspaceRole
from app.repositories.label_repository import LabelRepository
from app.repositories.project_repository import ProjectRepository
from app.repositories.task_repository import TaskRepository
from app.repositories.workspace_repository import WorkspaceRepository
from app.schemas.label import LabelCreateRequest, LabelUpdateRequest


class LabelService:
    def __init__(self, label_repository: LabelRepository, project_repository: ProjectRepository, task_repository: TaskRepository, workspace_repository: WorkspaceRepository):
        self.label_repository = label_repository
        self.project_repository = project_repository
        self.task_repository = task_repository
        self.workspace_repository = workspace_repository

    async def create_label(self, project_id: int, user_id: int, payload: LabelCreateRequest) -> Label:
        project = await self.project_repository.get_by_id(project_id)
        if not project:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
        if not await self._can_manage(project.workspace, user_id):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only project managers can create labels")
        return await self.label_repository.create(project_id=project_id, name=payload.name, color=payload.color)

    async def list_labels(self, project_id: int, user_id: int) -> list[Label]:
        project = await self.project_repository.get_by_id(project_id)
        if not project:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
        if not await self._can_access(project.workspace, user_id):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not allowed")
        return await self.label_repository.list_by_project(project_id)

    async def update_label(self, label_id: int, user_id: int, payload: LabelUpdateRequest) -> Label:
        label = await self.label_repository.get_by_id(label_id)
        if not label:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Label not found")
        if not await self._can_manage(label.project.workspace, user_id):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only project managers can update labels")
        return await self.label_repository.update(label, name=payload.name, color=payload.color)

    async def delete_label(self, label_id: int, user_id: int) -> None:
        label = await self.label_repository.get_by_id(label_id)
        if not label:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Label not found")
        if not await self._can_manage(label.project.workspace, user_id):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only project managers can delete labels")
        await self.label_repository.delete(label)

    async def attach_label_to_task(self, task_id: int, label_id: int, user_id: int) -> None:
        task = await self.task_repository.get_by_id(task_id)
        if not task:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
        label = await self.label_repository.get_by_id(label_id)
        if not label:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Label not found")
        if task.project_id != label.project_id:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Label does not belong to this project")
        if not await self._can_access(task.project.workspace, user_id):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not allowed")
        await self.label_repository.attach_to_task(task, label)

    async def detach_label_from_task(self, task_id: int, label_id: int, user_id: int) -> None:
        task = await self.task_repository.get_by_id(task_id)
        if not task:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
        label = await self.label_repository.get_by_id(label_id)
        if not label:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Label not found")
        if task.project_id != label.project_id:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Label does not belong to this project")
        if not await self._can_access(task.project.workspace, user_id):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not allowed")
        await self.label_repository.detach_from_task(task, label)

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
