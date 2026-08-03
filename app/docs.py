from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer


bearer_scheme = HTTPBearer(auto_error=False)


def custom_openapi(app: FastAPI):
    if app.openapi_schema:
        return app.openapi_schema

    openapi_schema = get_openapi(
        title="App API",
        version="1.0.0",
        description="FastAPI backend with auth, workspaces, projects, tasks, labels, comments, Redis cache, background tasks, and RBAC.",
        routes=app.routes,
        tags=[
            {"name": "Auth", "description": "Authentication and token management"},
            {"name": "Workspaces", "description": "Workspace management"},
            {"name": "Projects", "description": "Project management"},
            {"name": "Tasks", "description": "Task management"},
            {"name": "Labels", "description": "Label management"},
            {"name": "Comments", "description": "Comments on tasks"},
        ],
    )

    openapi_schema["servers"] = [{"url": "/api/v1", "description": "API v1"}]
    openapi_schema["security"] = [{"BearerAuth": []}]
    openapi_schema["components"] = {
        **openapi_schema.get("components", {}),
        "securitySchemes": {
            "BearerAuth": {
                "type": "http",
                "scheme": "bearer",
                "bearerFormat": "JWT",
            }
        },
    }

    app.openapi_schema = openapi_schema
    return app.openapi_schema
