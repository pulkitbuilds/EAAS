from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import AuthContext, require_permission
from app.core.database import get_db
from app.models.evaluation import Experiment
from app.schemas.evaluation import ExperimentCreate, ExperimentResponse

router = APIRouter(prefix="/experiments", tags=["Experiments"])


@router.post("", response_model=ExperimentResponse, status_code=status.HTTP_201_CREATED)
async def create_experiment(
    payload: ExperimentCreate,
    ctx: AuthContext = Depends(require_permission("evaluation:write")),
    db: AsyncSession = Depends(get_db),
):
    exp = Experiment(
        organization_id=ctx.organization_id,
        project_id=payload.project_id,
        name=payload.name,
        description=payload.description,
        tags=payload.tags,
    )
    db.add(exp)
    await db.commit()
    await db.refresh(exp)
    return exp


@router.get("", response_model=list[ExperimentResponse])
async def list_experiments(
    project_id: UUID | None = Query(default=None),
    ctx: AuthContext = Depends(require_permission("evaluation:read")),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Experiment)
    if project_id:
        stmt = stmt.where(Experiment.project_id == project_id)
    rows = (await db.scalars(stmt)).all()
    return list(rows)
