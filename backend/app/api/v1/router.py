from fastapi import APIRouter

from app.api.v1 import (
    analytics,
    datasets,
    evaluations,
    evaluators,
    experiments,
    projects,
    quality_gates,
    webhooks,
)

api_router = APIRouter()
api_router.include_router(projects.router)
api_router.include_router(datasets.router)
api_router.include_router(evaluators.router)
api_router.include_router(evaluations.router)
api_router.include_router(experiments.router)
api_router.include_router(quality_gates.router)
api_router.include_router(analytics.router)
api_router.include_router(webhooks.router)
