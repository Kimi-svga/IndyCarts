"""stats background tasks."""

import asyncio
from datetime import datetime, timedelta
from sqlalchemy import func, select
from backend.core.config import settings
from backend.core.logger import setup_logger
from backend.db.models import DailyStats, PvpBattle, Ticket, User, UserCard
from backend.db.session import AsyncSessionLocal

logger = setup_logger()


async def daily_stats_task() -> None:
    while True:
        await asyncio.sleep(3600)
        now = datetime.utcnow()
        if now.hour != 0:
            continue

        today = now.date()
        try:
            async with AsyncSessionLocal() as session:
                existing = (await session.execute(
                    select(DailyStats).where(DailyStats.date == today)
                )).scalar_one_or_none()
                if existing:
                    continue

                day_ago = now - timedelta(days=1)

                users_total = (await session.execute(select(func.count(User.id)))).scalar() or 0
                users_new = (await session.execute(
                    select(func.count(User.id)).where(User.created_at > day_ago)
                )).scalar() or 0
                money_total = (await session.execute(select(func.sum(User.balance)))).scalar() or 0
                cards_in_play = (await session.execute(select(func.count(UserCard.id)))).scalar() or 0
                pvp_battles = (await session.execute(
                    select(func.count(PvpBattle.id)).where(PvpBattle.created_at > day_ago)
                )).scalar() or 0
                plus_active = (await session.execute(
                    select(func.count(User.id)).where(
                        User.plus_tier == "indy_plus",
                        User.plus_expires_at > now,
                    )
                )).scalar() or 0

                session.add(DailyStats(
                    date=today,
                    users_total=users_total,
                    users_new=users_new,
                    money_total=money_total,
                    cards_in_play=cards_in_play,
                    pvp_battles=pvp_battles,
                    plus_active=plus_active,
                ))
                await session.commit()
                logger.info(f"📊 Daily stats за {today}")
        except Exception as e:
            logger.error(f"daily_stats: {e}")


async def ban_expire_task() -> None:
    while True:
        await asyncio.sleep(1800)
        try:
            async with AsyncSessionLocal() as session:
                now = datetime.utcnow()

                expired_users = (await session.execute(
                    select(User).where(
                        User.ban_level.in_(["ban", "mute"]),
                        User.ban_expires_at < now,
                        User.ban_expires_at.is_not(None),
                    )
                )).scalars().all()

                for u in expired_users:
                    u.ban_level = "none"
                    u.ban_expires_at = None

                if expired_users:
                    await session.commit()
                    logger.info(f"🔓 Баны истекли: {len(expired_users)}")
        except Exception as e:
            logger.error(f"ban_expire: {e}")


async def tickets_auto_close_task() -> None:
    while True:
        await asyncio.sleep(3600)
        try:
            async with AsyncSessionLocal() as session:
                cutoff = datetime.utcnow() - timedelta(hours=settings.SUPPORT_TICKET_AUTO_CLOSE_HOURS)

                stuck = (await session.execute(
                    select(Ticket).where(
                        Ticket.status.in_(["open", "pending"]),
                        Ticket.updated_at < cutoff,
                    )
                )).scalars().all()

                for t in stuck:
                    t.status = "closed"
                    t.closed_at = datetime.utcnow()

                await session.commit()
                if stuck:
                    logger.info(f"🎫 Авто-закрыто тикетов: {len(stuck)}")
        except Exception as e:
            logger.error(f"tickets_auto_close: {e}")
