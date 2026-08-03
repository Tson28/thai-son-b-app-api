import logging

from fastapi import FastAPI

from app.api.v1 import api_router
from app.core.logging_config import setup_logging
from app.db.session import init_db
from app.docs import custom_openapi

setup_logging()
logging.getLogger("app").info("Application starting")

app = FastAPI(
    title="App API",
    version="1.0.0",
    description="FastAPI backend with authentication, workspaces, projects, tasks, labels, comments, Redis cache, background tasks, RBAC, and API docs.",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)
app.include_router(api_router, prefix="/api/v1")
app.openapi = lambda: custom_openapi(app)


@app.on_event("startup")
async def startup_event() -> None:
    await init_db()
