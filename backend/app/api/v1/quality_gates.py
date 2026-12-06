from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import AuthContext, require_permission
from app.core.database import get_db
from app.models.evaluation import QualityGate
from app.schemas.evaluation import QualityGateCreate, QualityGateResponse

router = APIRouter(prefix="/quality-gates", tags=["Quality Gates"])


@router.post("", response_model=QualityGateResponse, status_code=status.HTTP_201_CREATED)
async def create_quality_gate(
    payload: QualityGateCreate,
    ctx: AuthContext = Depends(require_permission("gate:write")),
    db: AsyncSession = Depends(get_db),
):
    gate = QualityGate(
        organization_id=ctx.organization_id,
        project_id=payload.project_id,
        name=payload.name,
        rules=[r.model_dump() for r in payload.rules],
        baseline_run_id=payload.baseline_run_id,
        max_regression_pct=payload.max_regression_pct,
    )
    db.add(gate)
    await db.commit()
    await db.refresh(gate)
    return gate


@router.get("", response_model=list[QualityGateResponse])
async def list_quality_gates(
    project_id: UUID | None = Query(default=None),
    ctx: AuthContext = Depends(require_permission("gate:read")),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(QualityGate)
    if project_id:
        stmt = stmt.where(QualityGate.project_id == project_id)
    rows = (await db.scalars(stmt)).all()
    return list(rows)
