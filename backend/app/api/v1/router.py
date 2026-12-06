from fastapi import APIRouter

from app.api.v1 import dpr, health

api_router = APIRouter()
api_router.include_router(health.router, tags=["health"])
api_router.include_router(dpr.router, prefix="/dprs", tags=["dprs"])
