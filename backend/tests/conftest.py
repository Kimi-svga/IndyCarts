"""Pytest configuration and fixtures."""

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.pool import StaticPool

from backend.db.models import Base
from backend.db.session import AsyncSessionLocal


@pytest_asyncio.fixture
async def test_db():
    """In-memory SQLite database for testing."""
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    TestSessionLocal = async_sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )

    yield TestSessionLocal

    await engine.dispose()


@pytest.fixture
def mock_user():
    """Mock user object."""
    class MockUser:
        id = 1
        telegram_id = 123456789
        username = "testuser"
        balance = 1000
        snowflakes = 0
        daily_attempts = 5
        daily_streak = 0
        plus_tier = "free"
        ban_level = "none"

    return MockUser()
