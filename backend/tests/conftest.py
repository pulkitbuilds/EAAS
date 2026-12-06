from uuid import uuid4

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.database import current_tenant_id, get_db
from app.core.security import generate_api_key
from app.main import app
from app.models.base import Base
from app.models.tenant import APIKey, Organization, Project, Workspace


@pytest_asyncio.fixture
async def db_session():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    async with session_factory() as session:
        yield session

    await engine.dispose()


@pytest_asyncio.fixture
async def seeded_client(db_session: AsyncSession):
    org = Organization(id=uuid4(), name="Acme Corp", slug="acme", plan_tier="enterprise")
    db_session.add(org)
    await db_session.flush()

    ws = Workspace(id=uuid4(), organization_id=org.id, name="Default Workspace")
    db_session.add(ws)
    await db_session.flush()

    proj = Project(
        id=uuid4(),
        organization_id=org.id,
        workspace_id=ws.id,
        name="Fintech RAG",
        slug="fintech-rag",
    )
    db_session.add(proj)
    await db_session.flush()

    raw_key, prefix, key_hash = generate_api_key()
    api_key = APIKey(
        id=uuid4(),
        organization_id=org.id,
        project_id=proj.id,
        key_prefix=prefix,
        key_hash=key_hash,
        scopes=["*"],
    )
    db_session.add(api_key)
    await db_session.commit()

    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            yield {
                "client": client,
                "api_key": raw_key,
                "org_id": str(org.id),
                "workspace_id": str(ws.id),
                "project_id": str(proj.id),
            }
    finally:
        current_tenant_id.set(None)
        app.dependency_overrides.clear()
