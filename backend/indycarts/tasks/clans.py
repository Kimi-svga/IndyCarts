"""Фоновые задачи кланов и сезонного кубка."""

import asyncio
from datetime import datetime

from sqlalchemy import select

from backend.bot_instance import bot
from backend.core.logger import setup_logger
from backend.db.models import ClanInvite
from backend.db.session import AsyncSessionLocal
from backend.services.clan_update import finalize_cup_season, get_current_cup_season

logger = setup_logger()


async def clan_invites_expire_task() -> None:
    while True:
        await asyncio.sleep(3600)
        try:
            async with AsyncSessionLocal() as session:
                now = datetime.utcnow()
                expired = (await session.execute(
                    select(ClanInvite).where(
                        ClanInvite.status == "pending",
                        ClanInvite.expires_at < now,
                    )
                )).scalars().all()
                for invite in expired:
                    invite.status = "expired"
                    invite.resolved_at = now
                if expired:
                    await session.commit()
                    logger.info(f"📨 Приглашений протухло: {len(expired)}")
        except Exception as e:
            logger.error(f"clan_invites_expire: {e}")


async def clan_cup_season_task() -> None:
    """Завершает 30-дневный сезон кубка и открывает следующий."""
    while True:
        await asyncio.sleep(3600)
        try:
            async with AsyncSessionLocal() as session:
                season = await get_current_cup_season(session)
                if season.ends_at > datetime.utcnow():
                    continue
                notifications = await finalize_cup_season(session, season)
            for notification in notifications:
                try:
                    await bot.send_message(
                        notification["telegram_id"],
                        notification["text"],
                        parse_mode="HTML",
                    )
                except Exception:
                    pass
            if notifications:
                logger.info(
                    f"🏆 Кубок конструкторов S{season.number}: "
                    f"награды выданы, отправлено {len(notifications)}"
                )
        except Exception as e:
            logger.error(f"clan_cup_season: {e}")


async def clan_weekly_reset_task() -> None:
    """Совместимость со старым именем задачи."""
    await clan_cup_season_task()
