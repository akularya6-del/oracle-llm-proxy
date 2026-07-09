from collections.abc import AsyncGenerator
from contextlib import contextmanager

from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from oracle.config import get_settings

settings = get_settings()

# Async Engine (for FastAPI application)
async_engine = create_async_engine(
    settings.db.DATABASE_URL,
    pool_size=settings.db.pool_size,
    max_overflow=settings.db.max_overflow,
    echo=False,
)

AsyncSessionLocal = async_sessionmaker(
    async_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)

# Sync Engine (for Alembic migrations)
sync_engine = create_engine(
    settings.db.DATABASE_URL_SYNC,
    pool_size=settings.db.pool_size,
    max_overflow=settings.db.max_overflow,
    echo=False,
)


async def get_db() -> AsyncGenerator[AsyncSession]:
    """Dependency for FastAPI to get an async DB session."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()


@contextmanager
def get_sync_db():
    """Context manager for getting a sync DB session (used mainly by Alembic or scripts)."""
    with sync_engine.connect() as connection:
        yield connection
