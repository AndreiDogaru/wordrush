from fastapi import FastAPI

from app.health import router as health_router
from app.rooms.api import router as rooms_router

app = FastAPI(title="wordrush")
app.include_router(health_router)
app.include_router(rooms_router)
