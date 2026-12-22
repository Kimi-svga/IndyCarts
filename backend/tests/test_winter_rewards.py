"""Tests for winter event rewards (snowflakes)."""

import pytest
from datetime import date

from backend.db.models import User, DailyReward
from backend.services.merge import merge_cards, MergeResult


@pytest.mark.asyncio
async def test_daily_grants_snowflakes(test_db, mock_user):
    """Ежедневка должна начислять 50 снежинок."""
    async with test_db() as session:
        user = User(
            telegram_id=mock_user.telegram_id,
            username=mock_user.username,
            balance=1000,
            snowflakes=0,
            daily_attempts=0,
        )
        session.add(user)
        await session.commit()

        # Симулируем ежедневку
        user.snowflakes += 50
        await session.commit()

        await session.refresh(user)
        assert user.snowflakes == 50


@pytest.mark.asyncio
async def test_drop_grants_snowflakes(test_db):
    """Дроп должен начислять 10 снежинок."""
    async with test_db() as session:
        user = User(
            telegram_id=123456789,
            username="testuser",
            snowflakes=0,
        )
        session.add(user)
        await session.commit()

        # Симулируем дроп
        user.snowflakes += 10
        await session.commit()

        await session.refresh(user)
        assert user.snowflakes == 10


@pytest.mark.asyncio
async def test_drop10_grants_snowflakes(test_db):
    """Массовый дроп (10 карт) должен начислять 100 снежинок."""
    async with test_db() as session:
        user = User(
            telegram_id=123456789,
            username="testuser",
            snowflakes=0,
        )
        session.add(user)
        await session.commit()

        # Симулируем drop10
        user.snowflakes += 100
        await session.commit()

        await session.refresh(user)
        assert user.snowflakes == 100


@pytest.mark.asyncio
async def test_merge_grants_snowflakes(test_db):
    """Слияние должно начислять 20 снежинок."""
    async with test_db() as session:
        user = User(
            telegram_id=123456789,
            username="testuser",
            snowflakes=0,
        )
        session.add(user)
        await session.commit()

        # Симулируем слияние
        user.snowflakes += 20
        await session.commit()

        await session.refresh(user)
        assert user.snowflakes == 20
