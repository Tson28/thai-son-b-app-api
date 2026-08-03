from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.repositories.comment_repository import CommentRepository
from app.repositories.project_repository import ProjectRepository
from app.repositories.task_repository import TaskRepository
from app.repositories.user_repository import UserRepository
from app.repositories.workspace_repository import WorkspaceRepository
from app.schemas.comment import CommentCreateRequest, CommentResponse
from app.services.auth_service import AuthService
from app.services.comment_service import CommentService

router = APIRouter(tags=["Comments"])


def get_comment_service(session: AsyncSession = Depends(get_db)) -> CommentService:
    comment_repository = CommentRepository(session)
    task_repository = TaskRepository(session)
    project_repository = ProjectRepository(session)
    workspace_repository = WorkspaceRepository(session)
    return CommentService(comment_repository, task_repository, project_repository, workspace_repository)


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


@router.post("/tasks/{task_id}/comments", response_model=CommentResponse, status_code=status.HTTP_201_CREATED)
async def create_comment(
    task_id: int,
    payload: CommentCreateRequest,
    current_user=Depends(get_current_user),
    comment_service: CommentService = Depends(get_comment_service),
):
    comment = await comment_service.create_comment(task_id, current_user.id, payload.content)
    return CommentResponse(id=comment.id, task_id=comment.task_id, user_id=comment.user_id, content=comment.content, created_at=comment.created_at.isoformat())


@router.get("/tasks/{task_id}/comments", response_model=list[CommentResponse])
async def list_comments(
    task_id: int,
    current_user=Depends(get_current_user),
    comment_service: CommentService = Depends(get_comment_service),
):
    comments = await comment_service.list_comments(task_id, current_user.id)
    return [CommentResponse(id=comment.id, task_id=comment.task_id, user_id=comment.user_id, content=comment.content, created_at=comment.created_at.isoformat()) for comment in comments]


@router.delete("/comments/{comment_id}")
async def delete_comment(
    comment_id: int,
    current_user=Depends(get_current_user),
    comment_service: CommentService = Depends(get_comment_service),
):
    await comment_service.delete_comment(comment_id, current_user.id)
    return {"detail": "Comment deleted successfully"}
