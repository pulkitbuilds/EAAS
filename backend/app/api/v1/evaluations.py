from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import AuthContext, require_permission
from app.core.database import get_db
from app.models.evaluation import EvaluationResult, EvaluationRun
from app.orchestrator.tasks import dispatch_evaluation_run
from app.schemas.evaluation import CreateEvaluationRequest, EvaluationRunResponse

router = APIRouter(prefix="/evaluations", tags=["Evaluations"])


@router.post("", response_model=EvaluationRunResponse, status_code=status.HTTP_202_ACCEPTED)
async def trigger_evaluation(
    payload: CreateEvaluationRequest,
    ctx: AuthContext = Depends(require_permission("evaluation:write")),
    db: AsyncSession = Depends(get_db),
):
    run = EvaluationRun(
        organization_id=ctx.organization_id,
        project_id=payload.project_id,
        experiment_id=payload.experiment_id,
        dataset_version_id=payload.dataset_version_id,
        model_config_id=payload.model_config_id,
        prompt_version_id=payload.prompt_version_id,
        evaluator_ids=[str(e) for e in payload.evaluator_ids],
        execution_params=payload.execution_params,
        status="pending",
    )
    db.add(run)
    await db.commit()
    await db.refresh(run)

    task = dispatch_evaluation_run.delay(str(run.id))
    run.celery_task_id = task.id
    await db.commit()
    await db.refresh(run)
    return run


@router.get("/{run_id}", response_model=EvaluationRunResponse)
async def get_evaluation_run(
    run_id: UUID,
    ctx: AuthContext = Depends(require_permission("evaluation:read")),
    db: AsyncSession = Depends(get_db),
):
    run = await db.get(EvaluationRun, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Evaluation run not found")
    return run


@router.post("/{run_id}/cancel", status_code=status.HTTP_200_OK)
async def cancel_evaluation_run(
    run_id: UUID,
    ctx: AuthContext = Depends(require_permission("evaluation:write")),
    db: AsyncSession = Depends(get_db),
):
    run = await db.get(EvaluationRun, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Evaluation run not found")
    run.status = "cancelled"
    await db.commit()
    return {"id": str(run.id), "status": "cancelled"}


@router.get("/{run_id}/results")
async def list_evaluation_results(
    run_id: UUID,
    passed: bool | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    ctx: AuthContext = Depends(require_permission("evaluation:read")),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(EvaluationResult).where(EvaluationResult.evaluation_run_id == run_id)
    if passed is not None:
        stmt = stmt.where(EvaluationResult.passed == passed)
    total = await db.scalar(select(func.count()).select_from(stmt.subquery()))
    items = (await db.scalars(stmt.offset(offset).limit(limit))).all()
    return {"total": total or 0, "limit": limit, "offset": offset, "items": list(items)}
