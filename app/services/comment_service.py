from fastapi import HTTPException, status

from app.models.comment import Comment
from app.repositories.comment_repository import CommentRepository
from app.repositories.project_repository import ProjectRepository
from app.repositories.task_repository import TaskRepository
from app.repositories.workspace_repository import WorkspaceRepository


class CommentService:
    def __init__(self, comment_repository: CommentRepository, task_repository: TaskRepository, project_repository: ProjectRepository, workspace_repository: WorkspaceRepository):
        self.comment_repository = comment_repository
        self.task_repository = task_repository
        self.project_repository = project_repository
        self.workspace_repository = workspace_repository

    async def create_comment(self, task_id: int, user_id: int, content: str) -> Comment:
        task = await self.task_repository.get_by_id(task_id)
        if not task:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
        if not await self._can_access(task.project.workspace, user_id):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not allowed")
        return await self.comment_repository.create(task_id=task_id, user_id=user_id, content=content)

    async def list_comments(self, task_id: int, user_id: int) -> list[Comment]:
        task = await self.task_repository.get_by_id(task_id)
        if not task:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
        if not await self._can_access(task.project.workspace, user_id):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not allowed")
        return await self.comment_repository.list_by_task(task_id)

    async def delete_comment(self, comment_id: int, user_id: int) -> None:
        comment = await self.comment_repository.get_by_id(comment_id)
        if not comment:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Comment not found")
        if comment.user_id != user_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You can only delete your own comments")
        if not await self._can_access(comment.task.project.workspace, user_id):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not allowed")
        await self.comment_repository.delete(comment)

    async def _can_access(self, workspace, user_id: int) -> bool:
        if workspace.owner_id == user_id:
            return True
        member = await self.workspace_repository.get_member(workspace.id, user_id)
        return member is not None
