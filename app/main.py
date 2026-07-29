from fastapi import FastAPI

from app.api.v1 import api_router
from app.core.config import settings
from app.db.session import init_db

app = FastAPI(title="App API", version="1.0.0")
app.include_router(api_router, prefix="/api/v1")


@app.on_event("startup")
async def startup_event() -> None:
    await init_db()
