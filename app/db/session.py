"""Async database engine and session factory."""

from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.core.config import get_settings

settings = get_settings()

# Tests run on a fresh event loop per client, so pooled connections must not be reused
engine_options: dict = (
    {"poolclass": NullPool} if settings.app_env == "test" else {"pool_pre_ping": True}
)

engine = create_async_engine(settings.database_url, **engine_options)

SessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)

# Backward-compatible alias for modules that still use the old name
AsyncSessionLocal = SessionLocal


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Provide one async database session per request."""
    async with SessionLocal() as session:
        yield session
