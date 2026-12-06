from contextvars import ContextVar
from typing import AsyncGenerator
from uuid import UUID

from sqlalchemy import event, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import ORMExecuteState, Session, with_loader_criteria

from app.core.config import settings
from app.models.base import TenantMixin

current_tenant_id: ContextVar[UUID | None] = ContextVar("current_tenant_id", default=None)

async_engine = create_async_engine(
    settings.DATABASE_URL,
    pool_size=20,
    max_overflow=40,
    pool_pre_ping=True,
)
AsyncSessionLocal = async_sessionmaker(async_engine, expire_on_commit=False, class_=AsyncSession)


@event.listens_for(Session, "do_orm_execute")
def _enforce_tenant_isolation(execute_state: ORMExecuteState) -> None:
    """Automatically injects organization_id filter on all ORM SELECT/UPDATE/DELETE statements."""
    tenant_id = current_tenant_id.get()
    if (
        tenant_id is not None
        and not execute_state.is_column_load
        and not execute_state.is_relationship_load
    ):
        execute_state.statement = execute_state.statement.options(
            with_loader_criteria(
                TenantMixin,
                lambda cls: cls.organization_id == tenant_id,
                include_aliases=True,
            )
        )


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        tenant_id = current_tenant_id.get()
        if tenant_id and session.bind and session.bind.dialect.name == "postgresql":
            await session.execute(
                text("SELECT set_config('app.current_tenant_id', :tid, true)"),
                {"tid": str(tenant_id)},
            )
        yield session
