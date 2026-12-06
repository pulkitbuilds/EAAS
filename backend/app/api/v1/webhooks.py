from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import AuthContext, require_permission
from app.core.database import get_db
from app.core.security import encrypt_secret
from app.models.evaluation import Webhook
from app.schemas.evaluation import WebhookCreate, WebhookResponse

router = APIRouter(prefix="/webhooks", tags=["Webhooks"])


@router.post("", response_model=WebhookResponse, status_code=status.HTTP_201_CREATED)
async def create_webhook(
    payload: WebhookCreate,
    ctx: AuthContext = Depends(require_permission("webhook:write")),
    db: AsyncSession = Depends(get_db),
):
    wh = Webhook(
        organization_id=ctx.organization_id,
        project_id=payload.project_id,
        url=payload.url,
        secret_encrypted=encrypt_secret(payload.secret),
        events=payload.events,
    )
    db.add(wh)
    await db.commit()
    await db.refresh(wh)
    return wh


@router.get("", response_model=list[WebhookResponse])
async def list_webhooks(
    project_id: UUID | None = Query(default=None),
    ctx: AuthContext = Depends(require_permission("webhook:read")),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Webhook)
    if project_id:
        stmt = stmt.where(Webhook.project_id == project_id)
    rows = (await db.scalars(stmt)).all()
    return list(rows)
