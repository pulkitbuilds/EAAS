from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import AuthContext, require_permission
from app.core.database import get_db
from app.models.evaluation import EvaluationRun

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("")
async def get_project_analytics(
    project_id: UUID = Query(...),
    ctx: AuthContext = Depends(require_permission("evaluation:read")),
    db: AsyncSession = Depends(get_db),
):
    runs = (
        await db.scalars(
            select(EvaluationRun)
            .where(EvaluationRun.project_id == project_id, EvaluationRun.status == "completed")
            .order_by(EvaluationRun.created_at.asc())
            .limit(100)
        )
    ).all()

    trend = [
        {
            "run_id": str(r.id),
            "timestamp": r.created_at.isoformat(),
            "overall_quality": r.aggregate_metrics.get("overall_quality", 0.0),
            "faithfulness": r.aggregate_metrics.get("faithfulness", 0.0),
            "pass_rate": r.aggregate_metrics.get("pass_rate", 0.0),
            "p95_latency_ms": r.aggregate_metrics.get("p95_latency_ms", 0),
            "cost_usd": float(r.total_cost_usd),
        }
        for r in runs
    ]

    avg_quality = round(sum(t["overall_quality"] for t in trend) / len(trend), 4) if trend else 0.0
    total_spend = round(sum(t["cost_usd"] for t in trend), 4)

    return {
        "project_id": str(project_id),
        "total_completed_runs": len(runs),
        "average_quality_score": avg_quality,
        "total_evaluation_cost_usd": total_spend,
        "trend": trend,
    }
