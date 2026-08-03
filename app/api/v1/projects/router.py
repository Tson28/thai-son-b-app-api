from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.repositories.project_repository import ProjectRepository
from app.repositories.user_repository import UserRepository
from app.repositories.workspace_repository import WorkspaceRepository
from app.schemas.project import ProjectCreateRequest, ProjectResponse, ProjectUpdateRequest
from app.services.auth_service import AuthService
from app.services.project_service import ProjectService

router = APIRouter(tags=["Projects"])


def get_project_service(session: AsyncSession = Depends(get_db)) -> ProjectService:
    project_repository = ProjectRepository(session)
    workspace_repository = WorkspaceRepository(session)
    user_repository = UserRepository(session)
    return ProjectService(project_repository, workspace_repository, user_repository)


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


@router.post("/workspaces/{workspace_id}/projects", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
async def create_project(
    workspace_id: int,
    payload: ProjectCreateRequest,
    current_user=Depends(get_current_user),
    project_service: ProjectService = Depends(get_project_service),
):
    project = await project_service.create_project(workspace_id, current_user.id, payload)
    return ProjectResponse(
        id=project.id,
        workspace_id=project.workspace_id,
        name=project.name,
        description=project.description,
        is_archived=project.is_archived,
    )


@router.get("/projects/{project_id}", response_model=ProjectResponse)
async def get_project(
    project_id: int,
    current_user=Depends(get_current_user),
    project_service: ProjectService = Depends(get_project_service),
):
    project = await project_service.get_project(project_id, current_user.id)
    return ProjectResponse(
        id=project.id,
        workspace_id=project.workspace_id,
        name=project.name,
        description=project.description,
        is_archived=project.is_archived,
    )


@router.patch("/projects/{project_id}", response_model=ProjectResponse)
async def update_project(
    project_id: int,
    payload: ProjectUpdateRequest,
    current_user=Depends(get_current_user),
    project_service: ProjectService = Depends(get_project_service),
):
    project = await project_service.update_project(project_id, current_user.id, payload)
    return ProjectResponse(
        id=project.id,
        workspace_id=project.workspace_id,
        name=project.name,
        description=project.description,
        is_archived=project.is_archived,
    )


@router.delete("/projects/{project_id}")
async def delete_project(
    project_id: int,
    current_user=Depends(get_current_user),
    project_service: ProjectService = Depends(get_project_service),
):
    await project_service.delete_project(project_id, current_user.id)
    return {"detail": "Project deleted successfully"}


@router.patch("/projects/{project_id}/archive", response_model=ProjectResponse)
async def archive_project(
    project_id: int,
    current_user=Depends(get_current_user),
    project_service: ProjectService = Depends(get_project_service),
):
    project = await project_service.archive_project(project_id, current_user.id)
    return ProjectResponse(
        id=project.id,
        workspace_id=project.workspace_id,
        name=project.name,
        description=project.description,
        is_archived=project.is_archived,
    )
