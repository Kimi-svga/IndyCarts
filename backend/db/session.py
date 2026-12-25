"""Подключение к базе данных. SQLAlchemy 2.0 (async) + asyncpg."""

from sqlalchemy import inspect, text
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from backend.core.config import settings

engine = create_async_engine(
    settings.DATABASE_URL,
    echo=False,
    pool_size=5,
    max_overflow=10,
)

AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def init_db() -> None:
    """Создаёт таблицы, если их нет."""
    async with engine.begin() as conn:
        from backend.db.models import Base
        await conn.run_sync(Base.metadata.create_all)
        await conn.run_sync(_ensure_clan_badge_column)


def _ensure_clan_badge_column(sync_conn: Connection) -> None:
    inspector = inspect(sync_conn)
    if "clans" not in inspector.get_table_names():
        return
    columns = {column["name"] for column in inspector.get_columns("clans")}
    if "badge" not in columns:
        sync_conn.execute(text(
            "ALTER TABLE clans ADD COLUMN badge VARCHAR(32) NOT NULL DEFAULT 'shield'"
        ))


async def close_db() -> None:
    """Закрывает движок при остановке."""
    await engine.dispose() 
