from datetime import datetime, timedelta

import pytest
from sqlalchemy import create_engine, inspect, select, text

from backend.db.models import Clan, ClanCupSeason, ClanMember, User
from backend.db.session import _ensure_clan_update_columns
from backend.services.clan import get_clan_bonuses, deposit
from backend.services.clan_update import (
    award_daily_task,
    buy_clan_boost,
    claim_daily_norm,
    finalize_cup_season,
    get_daily_norm,
    get_racing_profile,
    grant_clan_level_up_rewards,
    upgrade_clan,
    upgrade_racing_part,
)


async def make_clan(session, treasury=100_000):
    user = User(
        id=1,
        telegram_id=123456,
        username="leader",
        username_normalized="leader",
        balance=100_000,
        daily_attempts=0,
    )
    session.add(user)
    await session.flush()
    clan = Clan(
        id=1,
        name="Test Clan",
        tag="TEST",
        owner_id=user.id,
        level=1,
        xp=0,
        treasury=treasury,
        weekly_score=0,
        is_active=True,
        is_open=True,
    )
    session.add(clan)
    await session.flush()
    member = ClanMember(
        id=1,
        clan_id=clan.id,
        user_id=user.id,
        role="leader",
        contribution=0,
        daily_score=0,
    )
    session.add(member)
    await session.commit()
    return user, clan, member


@pytest.mark.asyncio
async def test_daily_tasks_have_caps_and_claim_once(test_db):
    async with test_db() as session:
        user, clan, member = await make_clan(session)

        assert await award_daily_task(session, user.id, "drop", 5) == 5
        assert await award_daily_task(session, user.id, "drop", 5) == 5
        assert await award_daily_task(session, user.id, "drop", 1) == 0

        daily = await get_daily_norm(session, user.id)
        assert daily["daily_score"] == 10
        assert daily["can_claim"] is True

        claim = await claim_daily_norm(session, user.id)
        assert claim.ok is True
        assert claim.data["points"] == 10
        assert clan.weekly_score == 10
        assert (await claim_daily_norm(session, user.id)).ok is False

        assert await award_daily_task(session, user.id, "trade", 1) == 20
        assert clan.weekly_score == 30


@pytest.mark.asyncio
async def test_daily_progress_resets_on_new_day(test_db):
    async with test_db() as session:
        user, clan, member = await make_clan(session)
        member.daily_score = 50
        member.last_daily_reset = datetime.utcnow() - timedelta(days=1)
        await session.commit()

        assert await award_daily_task(session, user.id, "trade", 1) == 20
        assert member.daily_score == 20


@pytest.mark.asyncio
async def test_treasury_upgrades_and_boost_affect_bonuses(test_db):
    async with test_db() as session:
        user, clan, member = await make_clan(session)

        result = await upgrade_clan(session, user, "garage")
        assert result.ok is True
        assert clan.garage_level == 1
        assert clan.treasury == 95_000

        result = await buy_clan_boost(session, user, "drop")
        assert result.ok is True
        assert clan.treasury == 85_000
        bonuses = get_clan_bonuses(clan.level, clan)
        assert bonuses.max_members == 12
        assert bonuses.drop_bonus == pytest.approx(0.10)


@pytest.mark.asyncio
async def test_garage_upgrade_scales_level_up_rewards(test_db):
    async with test_db() as session:
        user, clan, member = await make_clan(session)
        user.balance = 10_000
        await session.commit()

        result = await upgrade_racing_part(session, user, "bolide")
        assert result.ok is True
        assert result.data["bolide"]["level"] == 2
        assert result.data["payment"] == "clan_treasury"
        assert clan.treasury == 97_500
        profile = await get_racing_profile(session, user.id)
        assert profile["power"] == 3

        rewards = await grant_clan_level_up_rewards(session, clan, 1, 2)
        assert rewards[0]["money"] == 800
        assert rewards[0]["attempts"] == 1
        assert user.balance == 10_800


@pytest.mark.asyncio
async def test_cup_finalizes_month_and_resets_every_clan(test_db):
    async with test_db() as session:
        user, clan, member = await make_clan(session)
        clan.weekly_score = 100
        now = datetime.utcnow()
        season = ClanCupSeason(
            number=1,
            starts_at=now - timedelta(days=30),
            ends_at=now - timedelta(days=1),
            is_active=True,
            is_finished=False,
        )
        session.add(season)
        await session.commit()
        user.balance = 0

        notifications = await finalize_cup_season(session, season)

        assert season.is_finished is True
        assert season.is_active is False
        assert clan.weekly_score == 0
        assert user.balance == 500_000
        assert len(notifications) == 1
        next_season = (await session.execute(
            select(ClanCupSeason).where(ClanCupSeason.number == 2)
        )).scalar_one()
        assert next_season.is_active is True


@pytest.mark.asyncio
async def test_deposit_levels_up_and_grants_garage_scaled_rewards(test_db):
    async with test_db() as session:
        user, clan, member = await make_clan(session)
        clan.xp = 49_000
        user.balance = 100_000
        await session.commit()

        result = await deposit(session, user, 1_000)

        assert result.ok is True
        assert result.data["leveled_up"] is True
        assert clan.level == 2
        assert clan.treasury == 101_000
        assert result.data["level_up_rewards"][0]["money"] == 700
        assert user.balance == 99_700


def test_clan_update_migration_adds_columns_to_existing_table():
    engine = create_engine("sqlite:///:memory:")
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE clans (id INTEGER PRIMARY KEY)"))
        _ensure_clan_update_columns(connection)
        columns = {column["name"] for column in inspect(connection).get_columns("clans")}
    engine.dispose()

    assert {
        "garage_level",
        "aerodynamics_level",
        "engine_level",
        "boost_type",
        "boost_ends_at",
    } <= columns
