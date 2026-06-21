from fastapi import APIRouter
from app.api.v1.routers import tasks

api_router = APIRouter()
api_router.include_router(tasks.router, prefix="/tasks", tags=["tasks"])
