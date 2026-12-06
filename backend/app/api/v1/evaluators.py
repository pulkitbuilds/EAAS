from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import AuthContext, require_permission
from app.core.database import get_db
from app.models.evaluation import Evaluator
from app.schemas.evaluation import EvaluatorCreate, EvaluatorResponse

router = APIRouter(prefix="/evaluators", tags=["Evaluators"])


@router.post("", response_model=EvaluatorResponse, status_code=status.HTTP_201_CREATED)
async def create_evaluator(
    payload: EvaluatorCreate,
    ctx: AuthContext = Depends(require_permission("evaluator:write")),
    db: AsyncSession = Depends(get_db),
):
    ev = Evaluator(
        organization_id=ctx.organization_id,
        project_id=payload.project_id,
        name=payload.name,
        slug=payload.slug,
        category=payload.category,
        implementation_type=payload.implementation_type,
        config=payload.config,
        code_or_prompt=payload.code_or_prompt,
        threshold=payload.threshold,
        is_builtin=False,
    )
    db.add(ev)
    await db.commit()
    await db.refresh(ev)
    return ev


@router.get("", response_model=list[EvaluatorResponse])
async def list_evaluators(
    category: str | None = Query(default=None),
    ctx: AuthContext = Depends(require_permission("evaluator:read")),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Evaluator)
    if category:
        stmt = stmt.where(Evaluator.category == category)
    rows = (await db.scalars(stmt)).all()
    return list(rows)
