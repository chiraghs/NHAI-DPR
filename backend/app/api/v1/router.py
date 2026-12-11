from fastapi import APIRouter

from app.api.v1 import documents, dpr, export, health, observations, projects

api_router = APIRouter()
api_router.include_router(health.router, tags=["health"])
api_router.include_router(dpr.router, prefix="/dprs", tags=["dprs"])
api_router.include_router(projects.router, prefix="/projects", tags=["projects"])
api_router.include_router(documents.router, prefix="/documents", tags=["documents"])
api_router.include_router(observations.router, prefix="/observations", tags=["observations"])
api_router.include_router(export.router, prefix="/export", tags=["export"])
