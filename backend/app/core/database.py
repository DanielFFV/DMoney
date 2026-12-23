"""
Configuración de base de datos SQLAlchemy 2.0 async.

Motor, sesión y función de inicialización.
"""

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.core.config import settings


class Base(DeclarativeBase):
    """Base declarativa para modelos SQLAlchemy."""
    pass


engine = create_async_engine(
    settings.database_url,
    echo=settings.app_debug,
    pool_pre_ping=True,
)

AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


async def get_session() -> AsyncSession:
    """Dependency para FastAPI: sesión de DB por request."""
    async with AsyncSessionLocal() as session:
        yield session


async def init_db() -> None:
    """Inicializa tablas (solo para dev/testing)."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
