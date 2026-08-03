from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.repositories.label_repository import LabelRepository
from app.repositories.project_repository import ProjectRepository
from app.repositories.task_repository import TaskRepository
from app.repositories.user_repository import UserRepository
from app.repositories.workspace_repository import WorkspaceRepository
from app.schemas.label import LabelCreateRequest, LabelResponse, LabelUpdateRequest
from app.services.auth_service import AuthService
from app.services.label_service import LabelService

router = APIRouter(tags=["Labels"])


def get_label_service(session: AsyncSession = Depends(get_db)) -> LabelService:
    label_repository = LabelRepository(session)
    project_repository = ProjectRepository(session)
    task_repository = TaskRepository(session)
    workspace_repository = WorkspaceRepository(session)
    return LabelService(label_repository, project_repository, task_repository, workspace_repository)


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


@router.post("/projects/{project_id}/labels", response_model=LabelResponse, status_code=status.HTTP_201_CREATED)
async def create_label(
    project_id: int,
    payload: LabelCreateRequest,
    current_user=Depends(get_current_user),
    label_service: LabelService = Depends(get_label_service),
):
    label = await label_service.create_label(project_id, current_user.id, payload)
    return LabelResponse(id=label.id, project_id=label.project_id, name=label.name, color=label.color)


@router.get("/projects/{project_id}/labels", response_model=list[LabelResponse])
async def list_labels(
    project_id: int,
    current_user=Depends(get_current_user),
    label_service: LabelService = Depends(get_label_service),
):
    labels = await label_service.list_labels(project_id, current_user.id)
    return [LabelResponse(id=label.id, project_id=label.project_id, name=label.name, color=label.color) for label in labels]


@router.patch("/labels/{label_id}", response_model=LabelResponse)
async def update_label(
    label_id: int,
    payload: LabelUpdateRequest,
    current_user=Depends(get_current_user),
    label_service: LabelService = Depends(get_label_service),
):
    label = await label_service.update_label(label_id, current_user.id, payload)
    return LabelResponse(id=label.id, project_id=label.project_id, name=label.name, color=label.color)


@router.delete("/labels/{label_id}")
async def delete_label(
    label_id: int,
    current_user=Depends(get_current_user),
    label_service: LabelService = Depends(get_label_service),
):
    await label_service.delete_label(label_id, current_user.id)
    return {"detail": "Label deleted successfully"}


@router.post("/tasks/{task_id}/labels/{label_id}")
async def attach_label_to_task(
    task_id: int,
    label_id: int,
    current_user=Depends(get_current_user),
    label_service: LabelService = Depends(get_label_service),
):
    await label_service.attach_label_to_task(task_id, label_id, current_user.id)
    return {"detail": "Label attached to task successfully"}


@router.delete("/tasks/{task_id}/labels/{label_id}")
async def detach_label_from_task(
    task_id: int,
    label_id: int,
    current_user=Depends(get_current_user),
    label_service: LabelService = Depends(get_label_service),
):
    await label_service.detach_label_from_task(task_id, label_id, current_user.id)
    return {"detail": "Label detached from task successfully"}
