from fastapi import APIRouter

from app.api.v1.auth.router import router as auth_router
from app.api.v1.comments.router import router as comments_router
from app.api.v1.labels.router import router as labels_router
from app.api.v1.projects.router import router as projects_router
from app.api.v1.tasks.router import router as tasks_router
from app.api.v1.users.router import router as users_router
from app.api.v1.workspaces.router import router as workspaces_router

api_router = APIRouter()
api_router.include_router(auth_router, prefix="/auth", tags=["auth"])
api_router.include_router(users_router, prefix="/users", tags=["users"])
api_router.include_router(workspaces_router, prefix="/workspaces", tags=["workspaces"])
api_router.include_router(projects_router, prefix="", tags=["projects"])
api_router.include_router(tasks_router, prefix="", tags=["tasks"])
api_router.include_router(labels_router, prefix="", tags=["labels"])
api_router.include_router(comments_router, prefix="", tags=["comments"])
