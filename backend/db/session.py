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
        await conn.run_sync(_ensure_clan_update_columns)
        await conn.run_sync(_ensure_promo_expires_column)


def _ensure_clan_badge_column(sync_conn: Connection) -> None:
    inspector = inspect(sync_conn)
    if "clans" not in inspector.get_table_names():
        return
    columns = {column["name"] for column in inspector.get_columns("clans")}
    if "badge" not in columns:
        sync_conn.execute(text(
            "ALTER TABLE clans ADD COLUMN badge VARCHAR(32) NOT NULL DEFAULT 'shield'"
        ))


def _ensure_clan_update_columns(sync_conn: Connection) -> None:
    inspector = inspect(sync_conn)
    if "clans" not in inspector.get_table_names():
        return
    columns = {column["name"] for column in inspector.get_columns("clans")}
    additions = {
        "garage_level": "INTEGER NOT NULL DEFAULT 0",
        "aerodynamics_level": "INTEGER NOT NULL DEFAULT 0",
        "engine_level": "INTEGER NOT NULL DEFAULT 0",
        "boost_type": "VARCHAR(16)",
        "boost_ends_at": "TIMESTAMP",
    }
    for name, definition in additions.items():
        if name not in columns:
            sync_conn.execute(text(
                f"ALTER TABLE clans ADD COLUMN {name} {definition}"
            ))


def _ensure_promo_expires_column(sync_conn: Connection) -> None:
    inspector = inspect(sync_conn)
    if "promocodes" not in inspector.get_table_names():
        return
    columns = {column["name"] for column in inspector.get_columns("promocodes")}
    if "expires_at" not in columns:
        sync_conn.execute(text(
            "ALTER TABLE promocodes ADD COLUMN expires_at TIMESTAMP"
        ))


async def close_db() -> None:
    """Закрывает движок при остановке."""
    await engine.dispose() 
