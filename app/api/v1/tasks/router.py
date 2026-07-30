from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.repositories.project_repository import ProjectRepository
from app.repositories.task_repository import TaskRepository
from app.repositories.user_repository import UserRepository
from app.repositories.workspace_repository import WorkspaceRepository
from app.schemas.task import TaskCreateRequest, TaskResponse, TaskUpdateRequest
from app.services.auth_service import AuthService
from app.services.task_service import TaskService

router = APIRouter()


def get_task_service(session: AsyncSession = Depends(get_db)) -> TaskService:
    task_repository = TaskRepository(session)
    project_repository = ProjectRepository(session)
    workspace_repository = WorkspaceRepository(session)
    user_repository = UserRepository(session)
    return TaskService(task_repository, project_repository, workspace_repository, user_repository)


async def get_current_user(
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
    return user


@router.post("/projects/{project_id}/tasks", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
async def create_task(
    project_id: int,
    payload: TaskCreateRequest,
    current_user=Depends(get_current_user),
    task_service: TaskService = Depends(get_task_service),
):
    task = await task_service.create_task(project_id, current_user.id, payload)
    return TaskResponse(
        id=task.id,
        project_id=task.project_id,
        title=task.title,
        description=task.description,
        status=task.status,
        priority=task.priority,
        assignee_id=task.assignee_id,
        due_date=task.due_date,
    )


@router.get("/tasks/{task_id}", response_model=TaskResponse)
async def get_task(
    task_id: int,
    current_user=Depends(get_current_user),
    task_service: TaskService = Depends(get_task_service),
):
    task = await task_service.get_task(task_id, current_user.id)
    return TaskResponse(
        id=task.id,
        project_id=task.project_id,
        title=task.title,
        description=task.description,
        status=task.status,
        priority=task.priority,
        assignee_id=task.assignee_id,
        due_date=task.due_date,
    )


@router.patch("/tasks/{task_id}", response_model=TaskResponse)
async def update_task(
    task_id: int,
    payload: TaskUpdateRequest,
    current_user=Depends(get_current_user),
    task_service: TaskService = Depends(get_task_service),
):
    task = await task_service.update_task(task_id, current_user.id, payload)
    return TaskResponse(
        id=task.id,
        project_id=task.project_id,
        title=task.title,
        description=task.description,
        status=task.status,
        priority=task.priority,
        assignee_id=task.assignee_id,
        due_date=task.due_date,
    )


@router.delete("/tasks/{task_id}")
async def delete_task(
    task_id: int,
    current_user=Depends(get_current_user),
    task_service: TaskService = Depends(get_task_service),
):
    await task_service.delete_task(task_id, current_user.id)
    return {"detail": "Task deleted successfully"}
