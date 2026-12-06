from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import AuthContext, require_permission
from app.core.database import get_db
from app.models.tenant import Project
from app.schemas.project import ProjectCreate, ProjectResponse

router = APIRouter(prefix="/projects", tags=["Projects"])


@router.post("", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
async def create_project(
    payload: ProjectCreate,
    ctx: AuthContext = Depends(require_permission("project:write")),
    db: AsyncSession = Depends(get_db),
):
    project = Project(
        organization_id=ctx.organization_id,
        workspace_id=payload.workspace_id,
        name=payload.name,
        slug=payload.slug,
        default_config=payload.default_config,
    )
    db.add(project)
    await db.commit()
    await db.refresh(project)
    return project


@router.get("", response_model=list[ProjectResponse])
async def list_projects(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    ctx: AuthContext = Depends(require_permission("project:read")),
    db: AsyncSession = Depends(get_db),
):
    rows = (await db.scalars(select(Project).offset(offset).limit(limit))).all()
    return list(rows)
