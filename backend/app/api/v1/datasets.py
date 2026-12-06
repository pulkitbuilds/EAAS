import hashlib
import json
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import AuthContext, require_permission
from app.core.database import get_db
from app.models.dataset import Dataset, DatasetVersion, TestCase
from app.schemas.dataset import DatasetCreate, DatasetVersionResponse

router = APIRouter(prefix="/datasets", tags=["Datasets"])


@router.post("", response_model=DatasetVersionResponse, status_code=status.HTTP_201_CREATED)
async def create_dataset(
    payload: DatasetCreate,
    ctx: AuthContext = Depends(require_permission("dataset:write")),
    db: AsyncSession = Depends(get_db),
):
    dataset = Dataset(
        organization_id=ctx.organization_id,
        project_id=payload.project_id,
        name=payload.name,
        description=payload.description,
        tags=payload.tags,
    )
    db.add(dataset)
    await db.flush()

    raw_bytes = json.dumps([tc.model_dump() for tc in payload.test_cases], sort_keys=True).encode()
    content_hash = hashlib.sha256(raw_bytes).hexdigest()

    split_stats: dict[str, int] = {}
    for tc in payload.test_cases:
        split_stats[tc.split] = split_stats.get(tc.split, 0) + 1

    version = DatasetVersion(
        organization_id=ctx.organization_id,
        dataset_id=dataset.id,
        version_number=1,
        content_hash=content_hash,
        row_count=len(payload.test_cases),
        split_stats=split_stats,
    )
    db.add(version)
    await db.flush()

    for tc in payload.test_cases:
        db.add(
            TestCase(
                organization_id=ctx.organization_id,
                dataset_version_id=version.id,
                split=tc.split,
                input_payload=tc.input_payload,
                expected_output=tc.expected_output,
                ground_truth=tc.ground_truth,
                context_documents=tc.context_documents,
                meta=tc.metadata,
                tags=tc.tags,
            )
        )

    await db.commit()
    await db.refresh(version)
    return version


@router.get("")
async def list_datasets(
    project_id: UUID | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    ctx: AuthContext = Depends(require_permission("dataset:read")),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Dataset)
    if project_id:
        stmt = stmt.where(Dataset.project_id == project_id)
    total = await db.scalar(select(func.count()).select_from(stmt.subquery()))
    items = (await db.scalars(stmt.offset(offset).limit(limit))).all()
    return {"total": total or 0, "limit": limit, "offset": offset, "items": list(items)}
