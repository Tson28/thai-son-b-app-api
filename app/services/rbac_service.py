from __future__ import annotations

from enum import Enum
from typing import Any, Callable

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.models.comment import Comment
from app.models.label import Label
from app.models.project import Project
from app.models.task import Task
from app.models.workspace import Workspace, WorkspaceMember, WorkspaceRole
from app.repositories.user_repository import UserRepository
from app.repositories.workspace_repository import WorkspaceRepository


class Permission(str, Enum):
    VIEW = "VIEW"
    EDIT = "EDIT"
    DELETE = "DELETE"
    MANAGE = "MANAGE"


class RBACService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.workspace_repository = WorkspaceRepository(session)
        self.user_repository = UserRepository(session)

    async def get_current_workspace_role(self, user_id: int, workspace_id: int) -> tuple[WorkspaceMember | None, WorkspaceRole | None]:
        workspace = await self.workspace_repository.get_by_id(workspace_id)
        if not workspace:
            return None, None
        if workspace.owner_id == user_id:
            return None, WorkspaceRole.OWNER
        member = await self.workspace_repository.get_member(workspace_id, user_id)
        if member is None:
            return None, None
        return member, WorkspaceRole(member.role.upper())

    async def enforce_workspace_permission(self, user_id: int, workspace_id: int, permission: Permission) -> Workspace:
        workspace = await self.workspace_repository.get_by_id(workspace_id)
        if not workspace:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workspace not found")

        if workspace.owner_id == user_id:
            return workspace

        member = await self.workspace_repository.get_member(workspace_id, user_id)
        if member is None:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not allowed")

        role_rank = {
            WorkspaceRole.VIEWER.value: 0,
            WorkspaceRole.EDITOR.value: 1,
            WorkspaceRole.ADMIN.value: 2,
            WorkspaceRole.OWNER.value: 3,
        }
        required_rank = {
            Permission.VIEW: 0,
            Permission.EDIT: 1,
            Permission.DELETE: 2,
            Permission.MANAGE: 2,
        }[permission]

        role_value = role_rank.get(member.role.upper(), 0)
        if role_value < required_rank:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permission")
        return workspace

    async def enforce_project_permission(self, user_id: int, project_id: int, permission: Permission) -> Project:
        project = await self._get_project(project_id)
        if not project:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
        await self.enforce_workspace_permission(user_id, project.workspace_id, permission)
        return project

    async def enforce_task_permission(self, user_id: int, task_id: int, permission: Permission) -> Task:
        task = await self._get_task(task_id)
        if not task:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
        await self.enforce_project_permission(user_id, task.project_id, permission)
        return task

    async def enforce_label_permission(self, user_id: int, label_id: int, permission: Permission) -> Label:
        label = await self._get_label(label_id)
        if not label:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Label not found")
        await self.enforce_project_permission(user_id, label.project_id, permission)
        return label

    async def enforce_comment_permission(self, user_id: int, comment_id: int, permission: Permission) -> Comment:
        comment = await self._get_comment(comment_id)
        if not comment:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Comment not found")
        await self.enforce_task_permission(user_id, comment.task_id, permission)
        return comment

    async def _get_project(self, project_id: int) -> Project | None:
        result = await self.session.execute(
            __import__("sqlalchemy").select(Project).where(Project.id == project_id)
        )
        return result.scalar_one_or_none()

    async def _get_task(self, task_id: int) -> Task | None:
        result = await self.session.execute(
            __import__("sqlalchemy").select(Task).where(Task.id == task_id)
        )
        return result.scalar_one_or_none()

    async def _get_label(self, label_id: int) -> Label | None:
        result = await self.session.execute(
            __import__("sqlalchemy").select(Label).where(Label.id == label_id)
        )
        return result.scalar_one_or_none()

    async def _get_comment(self, comment_id: int) -> Comment | None:
        result = await self.session.execute(
            __import__("sqlalchemy").select(Comment).where(Comment.id == comment_id)
        )
        return result.scalar_one_or_none()


async def get_rbac_service(session: AsyncSession = Depends(get_db)) -> RBACService:
    return RBACService(session)


def require_permission(permission: Permission):
    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        async def wrapper(*args: Any, **kwargs: Any) -> Any:
            request: Request | None = kwargs.get("request")
            if request is None:
                raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Request context missing")

            user_id = getattr(request.state, "current_user_id", None)
            if user_id is None:
                raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")

            rbac_service: RBACService = kwargs.get("rbac_service")
            if rbac_service is None:
                raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="RBAC service missing")

            resource_type = kwargs.get("resource_type")
            resource_id = kwargs.get("resource_id")
            if resource_type is None or resource_id is None:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Resource context missing")

            if resource_type == "workspace":
                await rbac_service.enforce_workspace_permission(user_id, int(resource_id), permission)
            elif resource_type == "project":
                await rbac_service.enforce_project_permission(user_id, int(resource_id), permission)
            elif resource_type == "task":
                await rbac_service.enforce_task_permission(user_id, int(resource_id), permission)
            elif resource_type == "label":
                await rbac_service.enforce_label_permission(user_id, int(resource_id), permission)
            elif resource_type == "comment":
                await rbac_service.enforce_comment_permission(user_id, int(resource_id), permission)
            else:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported resource type")

            return await func(*args, **kwargs)

        return wrapper

    return decorator
