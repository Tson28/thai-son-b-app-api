from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.repositories.user_repository import UserRepository
from app.repositories.workspace_repository import WorkspaceRepository
from app.schemas.workspace import (
    WorkspaceCreateRequest,
    WorkspaceInviteRequest,
    WorkspaceResponse,
    WorkspaceUpdateRequest,
)
from app.services.auth_service import AuthService
from app.services.workspace_service import WorkspaceService

router = APIRouter(tags=["Workspaces"])


def get_workspace_service(session: AsyncSession = Depends(get_db)) -> WorkspaceService:
    workspace_repository = WorkspaceRepository(session)
    user_repository = UserRepository(session)
    return WorkspaceService(workspace_repository, user_repository)


async def get_current_user(
    request: Request,
    authorization: str | None = Header(default=None, alias="Authorization"),
    session: AsyncSession = Depends(get_db),
):
    if not authorization:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")

    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authentication scheme")

    auth_service = AuthService(UserRepository(session))
    token_data = auth_service.decode_token(token)
    user_id = int(token_data.get("sub"))
    user = await UserRepository(session).get_by_id(user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    request.state.current_user_id = user.id
    return user


@router.post("", response_model=WorkspaceResponse, status_code=status.HTTP_201_CREATED)
async def create_workspace(
    payload: WorkspaceCreateRequest,
    current_user=Depends(get_current_user),
    workspace_service: WorkspaceService = Depends(get_workspace_service),
):
    workspace = await workspace_service.create_workspace(current_user.id, payload)
    return WorkspaceResponse(
        id=workspace.id,
        name=workspace.name,
        description=workspace.description,
        owner_id=workspace.owner_id,
        is_active=workspace.is_active,
        members=[],
    )


@router.get("/{workspace_id}", response_model=WorkspaceResponse)
async def get_workspace(
    workspace_id: int,
    current_user=Depends(get_current_user),
    workspace_service: WorkspaceService = Depends(get_workspace_service),
):
    workspace = await workspace_service.get_workspace(workspace_id, current_user.id)
    return WorkspaceResponse(
        id=workspace.id,
        name=workspace.name,
        description=workspace.description,
        owner_id=workspace.owner_id,
        is_active=workspace.is_active,
        members=[
            {"id": member.id, "user_id": member.user_id, "role": member.role}
            for member in workspace.members
        ],
    )


@router.patch("/{workspace_id}", response_model=WorkspaceResponse)
async def update_workspace(
    workspace_id: int,
    payload: WorkspaceUpdateRequest,
    current_user=Depends(get_current_user),
    workspace_service: WorkspaceService = Depends(get_workspace_service),
):
    workspace = await workspace_service.update_workspace(workspace_id, current_user.id, payload)
    return WorkspaceResponse(
        id=workspace.id,
        name=workspace.name,
        description=workspace.description,
        owner_id=workspace.owner_id,
        is_active=workspace.is_active,
        members=[
            {"id": member.id, "user_id": member.user_id, "role": member.role}
            for member in workspace.members
        ],
    )


@router.delete("/{workspace_id}")
async def delete_workspace(
    workspace_id: int,
    current_user=Depends(get_current_user),
    workspace_service: WorkspaceService = Depends(get_workspace_service),
):
    await workspace_service.delete_workspace(workspace_id, current_user.id)
    return {"detail": "Workspace deleted successfully"}


@router.post("/{workspace_id}/members", response_model=WorkspaceResponse, status_code=status.HTTP_201_CREATED)
async def add_member(
    workspace_id: int,
    payload: WorkspaceInviteRequest,
    current_user=Depends(get_current_user),
    workspace_service: WorkspaceService = Depends(get_workspace_service),
):
    await workspace_service.add_member(workspace_id, current_user.id, payload)
    workspace = await workspace_service.get_workspace(workspace_id, current_user.id)
    return WorkspaceResponse(
        id=workspace.id,
        name=workspace.name,
        description=workspace.description,
        owner_id=workspace.owner_id,
        is_active=workspace.is_active,
        members=[
            {"id": member.id, "user_id": member.user_id, "role": member.role}
            for member in workspace.members
        ],
    )


@router.delete("/{workspace_id}/members/{user_id}")
async def remove_member(
    workspace_id: int,
    user_id: int,
    current_user=Depends(get_current_user),
    workspace_service: WorkspaceService = Depends(get_workspace_service),
):
    await workspace_service.remove_member(workspace_id, user_id, current_user.id)
    return {"detail": "Member removed successfully"}
