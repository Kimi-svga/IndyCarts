import os
from datetime import datetime, timedelta

import pytest
from fastapi.responses import JSONResponse

os.environ.setdefault("BOT_TOKEN", "123456789:ABCDEFGHIJKLMNOPQRSTUVWXYZABCDEFGHI")
os.environ.setdefault("WEBHOOK_SECRET", "test-secret")
os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://user:password@localhost:5432/test")
os.environ.setdefault("RENDER_EXTERNAL_URL", "https://example.onrender.com")

from backend.api import admin as admin_api
from backend.api import health as health_api
from backend.api import users as users_api
from backend.core.version import APP_VERSION
from backend.db.models import AdminRole, Card, User, UserCard


def make_user(user_id: int, **overrides) -> User:
    now = datetime.utcnow()
    values = {
        "id": user_id,
        "telegram_id": 1000 + user_id,
        "username": f"user{user_id}",
        "username_normalized": f"user{user_id}",
        "balance": 100 * user_id,
        "created_at": now,
        "updated_at": now,
        "last_seen_at": now,
        "plus_tier": "free",
    }
    values.update(overrides)
    return User(**values)


@pytest.mark.asyncio
async def test_system_stats_reads_real_database_metrics(test_db):
    now = datetime.utcnow()
    async with test_db() as session:
        session.add_all([
            make_user(
                1,
                balance=500,
                created_at=now,
                updated_at=now,
                plus_tier="indy_plus",
                plus_expires_at=now + timedelta(days=1),
            ),
            make_user(
                2,
                balance=250,
                created_at=now - timedelta(days=2),
                updated_at=now - timedelta(days=8),
            ),
        ])
        session.add(Card(
            id=1,
            name="Test card",
            rarity="basic",
            base_price=100,
            current_price=100,
            floor_price=50,
            ceiling_price=200,
        ))
        await session.flush()
        session.add(UserCard(id=1, user_id=1, card_id=1))
        await session.commit()

        result = await admin_api._dispatch_command(session, "system.stats", [], {})

    assert result == {
        "players": 2,
        "newToday": 1,
        "active7d": 1,
        "coinsInGame": 750,
        "cardsInPlay": 1,
        "plusActive": 1,
    }


@pytest.mark.asyncio
async def test_health_checks_database_and_reports_version(test_db, monkeypatch):
    monkeypatch.setattr(health_api, "AsyncSessionLocal", test_db)

    result = await health_api.api_health()

    assert result["status"] == "ok"
    assert result["version"] == APP_VERSION
    assert result["database"]["status"] == "ok"
    assert result["database"]["latency_ms"] >= 0


@pytest.mark.asyncio
async def test_health_reports_database_failure(monkeypatch):
    class BrokenSession:
        async def __aenter__(self):
            raise RuntimeError("database unavailable")

        async def __aexit__(self, *args):
            return None

    monkeypatch.setattr(health_api, "AsyncSessionLocal", BrokenSession)

    result = await health_api.api_health()

    assert isinstance(result, JSONResponse)
    assert result.status_code == 503


@pytest.mark.asyncio
async def test_me_returns_real_admin_role(test_db, monkeypatch):
    monkeypatch.setattr(users_api, "AsyncSessionLocal", test_db)
    user = make_user(1)
    async with test_db() as session:
        session.add(user)
        session.add(AdminRole(
            id=1,
            user_id=user.id,
            role="moderator",
            is_active=True,
        ))
        await session.commit()

    result = await users_api.get_me(user)

    assert result["role"] == "moderator"
    assert "admin" in result["badges"]
