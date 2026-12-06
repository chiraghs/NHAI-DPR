from fastapi import APIRouter

from app.api.v1 import dpr, health, observations

api_router = APIRouter()
api_router.include_router(health.router, tags=["health"])
api_router.include_router(dpr.router, prefix="/dprs", tags=["dprs"])
api_router.include_router(observations.router, prefix="/observations", tags=["observations"])
