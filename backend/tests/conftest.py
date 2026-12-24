"""
Configuración de pytest y fixtures compartidos.
"""

import os
import sys

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.pool import StaticPool

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.api.main import app
from app.core.database import Base as DomainBase
from app.core.security import hash_password
from app.infrastructure.database.models import CategoryModel, UserModel
from app.infrastructure.database.session import Base as InfraBase, get_session


# Engine en memoria para tests
@pytest.fixture(scope="session")
def engine():
    return create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )


@pytest.fixture(scope="function")
async def session(engine):
    async with engine.begin() as conn:
        await conn.run_sync(InfraBase.metadata.create_all)
        await conn.run_sync(DomainBase.metadata.create_all)
    async with AsyncSession(engine) as session:
        yield session
    async with engine.begin() as conn:
        await conn.run_sync(DomainBase.metadata.drop_all)
        await conn.run_sync(InfraBase.metadata.drop_all)


@pytest.fixture
def client(session):
    def override_get_session():
        yield session
    app.dependency_overrides[get_session] = override_get_session
    transport = ASGITransport(app=app)
    yield AsyncClient(transport=transport, base_url="http://test")
    app.dependency_overrides.clear()


@pytest.fixture
async def test_user(session: AsyncSession) -> UserModel:
    user = UserModel(
        email="test@example.com",
        hashed_password=hash_password("password123"),
    )
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user


@pytest.fixture
async def auth_headers(test_user: UserModel) -> dict:
    from app.core.security import create_access_token
    token = create_access_token(test_user.id)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
async def test_category(session: AsyncSession, test_user: UserModel) -> CategoryModel:
    category = CategoryModel(
        user_id=test_user.id,
        nombre="Alimentación",
        color="#ef4444",
    )
    session.add(category)
    await session.commit()
    await session.refresh(category)
    return category


# ── Usuario B (para pruebas de acceso entre cuentas) ──────────────────────


@pytest.fixture
async def test_user_b(session: AsyncSession) -> UserModel:
    """Segundo usuario, dueño de sus propios recursos."""
    user = UserModel(
        email="userb@example.com",
        hashed_password=hash_password("password123"),
    )
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user


@pytest.fixture
async def auth_headers_b(test_user_b: UserModel) -> dict:
    """Cabecera de autorización del usuario B."""
    from app.core.security import create_access_token

    token = create_access_token(test_user_b.id)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
async def client_a(session: AsyncSession, auth_headers: dict) -> AsyncClient:
    """Cliente HTTP autenticado como el usuario A (test_user)."""
    def override_get_session():
        yield session

    app.dependency_overrides[get_session] = override_get_session
    transport = ASGITransport(app=app)
    yield AsyncClient(
        transport=transport, base_url="http://test", headers=auth_headers
    )
    app.dependency_overrides.clear()


@pytest.fixture
async def client_b(session: AsyncSession, auth_headers_b: dict) -> AsyncClient:
    """Cliente HTTP autenticado como el usuario B."""
    def override_get_session():
        yield session

    app.dependency_overrides[get_session] = override_get_session
    transport = ASGITransport(app=app)
    yield AsyncClient(
        transport=transport, base_url="http://test", headers=auth_headers_b
    )
    app.dependency_overrides.clear()