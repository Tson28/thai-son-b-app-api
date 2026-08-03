from fastapi import APIRouter, BackgroundTasks, Depends, Header, HTTPException, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.repositories.project_repository import ProjectRepository
from app.repositories.task_repository import TaskRepository
from app.repositories.user_repository import UserRepository
from app.repositories.workspace_repository import WorkspaceRepository
from app.schemas.pagination import PaginationMeta, PaginatedResponse
from app.schemas.task import TaskCreateRequest, TaskResponse, TaskUpdateRequest
from app.services.auth_service import AuthService
from app.services.task_service import TaskService

router = APIRouter(tags=["Tasks"])


def get_task_service(session: AsyncSession = Depends(get_db)) -> TaskService:
    task_repository = TaskRepository(session)
    project_repository = ProjectRepository(session)
    workspace_repository = WorkspaceRepository(session)
    user_repository = UserRepository(session)
    return TaskService(task_repository, project_repository, workspace_repository, user_repository)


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


@router.get("/projects/{project_id}/tasks", response_model=PaginatedResponse)
async def list_project_tasks(
    project_id: int,
    status: str | None = Query(default=None),
    priority: str | None = Query(default=None),
    assignee_id: int | None = Query(default=None),
    search: str | None = Query(default=None),
    sort: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=10, ge=1),
    current_user=Depends(get_current_user),
    task_service: TaskService = Depends(get_task_service),
):
    result = await task_service.list_tasks(
        project_id,
        current_user.id,
        status=status,
        priority=priority,
        assignee_id=assignee_id,
        search=search,
        sort=sort,
        page=page,
        limit=limit,
    )
    total_pages = (result.total_items + limit - 1) // limit if limit else 0
    return PaginatedResponse(
        items=[
            TaskResponse(
                id=task.id,
                project_id=task.project_id,
                title=task.title,
                description=task.description,
                status=task.status,
                priority=task.priority,
                assignee_id=task.assignee_id,
                due_date=task.due_date,
            )
            for task in result.items
        ],
        meta=PaginationMeta(
            page=page,
            limit=limit,
            total_items=result.total_items,
            total_pages=total_pages,
            has_next=page < total_pages,
            has_previous=page > 1,
        ),
    )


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
    background_tasks: BackgroundTasks,
    current_user=Depends(get_current_user),
    task_service: TaskService = Depends(get_task_service),
):
    task = await task_service.update_task(task_id, current_user.id, payload)
    await task_service.queue_assignment_notification(task, current_user.id, background_tasks)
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
