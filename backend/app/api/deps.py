from dataclasses import dataclass
from uuid import UUID

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import current_tenant_id, get_db
from app.core.security import Role, has_permission, hash_api_key
from app.models.tenant import APIKey


@dataclass
class AuthContext:
    organization_id: UUID
    project_id: UUID | None
    role: Role
    actor_id: str


async def get_auth_context(
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
    db: AsyncSession = Depends(get_db),
) -> AuthContext:
    if not x_api_key:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing X-API-Key header")

    key_hash = hash_api_key(x_api_key)
    api_key = await db.scalar(select(APIKey).where(APIKey.key_hash == key_hash))
    if not api_key:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid API key")

    current_tenant_id.set(api_key.organization_id)
    return AuthContext(
        organization_id=api_key.organization_id,
        project_id=api_key.project_id,
        role=Role.ADMIN,
        actor_id=f"apikey:{api_key.key_prefix}",
    )


def require_permission(permission: str):
    async def _checker(ctx: AuthContext = Depends(get_auth_context)) -> AuthContext:
        if not has_permission(ctx.role, permission):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail=f"Missing permission: {permission}"
            )
        return ctx

    return _checker
