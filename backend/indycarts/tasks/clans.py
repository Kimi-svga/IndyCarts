"""clans background tasks."""

import asyncio
from datetime import datetime
from sqlalchemy import select
from backend.bot_instance import bot
from backend.core.logger import setup_logger
from backend.db.models import Clan, ClanMember, User
from backend.db.session import AsyncSessionLocal

logger = setup_logger()


async def clan_invites_expire_task() -> None:
    from backend.db.models import ClanInvite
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

                for inv in expired:
                    inv.status = "expired"
                    inv.resolved_at = now

                if expired:
                    await session.commit()
                    logger.info(f"📨 Приглашений протухло: {len(expired)}")
        except Exception as e:
            logger.error(f"clan_invites_expire: {e}")


async def clan_weekly_reset_task() -> None:
    """Раз в неделю сбрасывает weekly_score и выдаёт награды топ-10."""
    while True:
        await asyncio.sleep(3600)
        now = datetime.utcnow()
        if now.weekday() != 0 or now.hour != 0:
            continue

        try:
            async with AsyncSessionLocal() as session:
                top = (await session.execute(
                    select(Clan)
                    .where(Clan.is_active == True)
                    .order_by(Clan.weekly_score.desc())
                    .limit(10)
                )).scalars().all()

                if not top:
                    continue

                rewards = [
                    {"money": 500_000, "attempts": 20},
                    {"money": 300_000, "attempts": 15},
                    {"money": 150_000, "attempts": 10},
                    {"money": 50_000, "attempts": 5},
                    {"money": 50_000, "attempts": 5},
                    {"money": 25_000, "attempts": 3},
                    {"money": 25_000, "attempts": 3},
                    {"money": 25_000, "attempts": 3},
                    {"money": 25_000, "attempts": 3},
                    {"money": 25_000, "attempts": 3},
                ]

                for i, c in enumerate(top):
                    r = rewards[i] if i < len(rewards) else {"money": 10_000, "attempts": 1}

                    members = (await session.execute(
                        select(ClanMember).where(ClanMember.clan_id == c.id)
                    )).scalars().all()

                    for m in members:
                        user = await session.get(User, m.user_id)
                        if not user:
                            continue
                        user.balance += r["money"]
                        user.daily_attempts += r["attempts"]
                        try:
                            await bot.send_message(
                                user.telegram_id,
                                f"🏆 <b>Твой клан [{c.tag}] вошёл в топ-10!</b>\n\n"
                                f"Место: <b>#{i+1}</b>\n"
                                f"💰 +{r['money']:,} монет\n"
                                f"🎴 +{r['attempts']} попыток",
                                parse_mode="HTML",
                            )
                        except Exception:
                            pass

                    c.weekly_score = 0

                await session.commit()
                logger.info("🏆 Кубок конструкторов: награды выданы топ-10")

        except Exception as e:
            logger.error(f"clan_weekly_reset: {e}")
