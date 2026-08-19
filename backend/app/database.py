"""
Pechu AI — Async database engine and session factory.
"""

from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.config import settings

engine_options = {
    "echo": settings.debug,
    "pool_pre_ping": True,
}

if settings.is_azure_sql and settings.azure_sql_disable_pooling:
    # pyodbc pools independently from SQLAlchemy. Both layers must be disabled
    # for an idle Azure SQL free-tier database to reach zero sessions and pause.
    import pyodbc

    pyodbc.pooling = False
    engine_options["poolclass"] = NullPool

engine = create_async_engine(settings.database_url, **engine_options)

async_session_factory = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency that yields an async database session."""
    async with async_session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
