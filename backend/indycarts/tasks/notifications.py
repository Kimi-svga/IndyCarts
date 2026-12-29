"""Cron-уведомления бота."""

import asyncio
from datetime import datetime, time, timedelta

from aiogram.types import InlineKeyboardMarkup
from sqlalchemy import and_, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from backend.bot_instance import bot
from backend.bot.keyboards.notifications import (
    get_daily_reward_notification_keyboard,
    get_inactivity_notification_keyboard,
    get_plus_case_notification_keyboard,
)
from backend.core.logger import setup_logger
from backend.db.models import CronNotificationLog, DailyReward, User
from backend.db.session import AsyncSessionLocal

logger = setup_logger()

NOTIFICATION_CHECK_SECONDS = 3600
INACTIVITY_DAYS = 3

DAILY_REWARD_MESSAGE = (
    "📅 <b>Ежедневная награда ждёт!</b>\n\n"
    "Не пропусти монеты, попытки и снежинки за сегодня.\n"
    "Забери бонус одной кнопкой ниже 👇"
)
PLUS_DAILY_CASE_MESSAGE = (
    "💎 <b>Indy+ кейс уже доступен!</b>\n\n"
    "Сегодня тебе доступна ежедневная карта rare и выше.\n"
    "Открой кейс кнопкой ниже 👇"
)
INACTIVITY_MESSAGE = (
    "🥺 <b>Мы скучаем по тебе!</b>\n\n"
    "Твоя ежедневная награда уже готова.\n"
    "Возвращайся в Indy Carts за бонусами 👇"
)


async def _send_notification(
    session: AsyncSession,
    user_id: int,
    telegram_id: int,
    kind: str,
    dedupe_key: str,
    text: str,
    reply_markup: InlineKeyboardMarkup | None = None,
) -> bool:
    existing = (await session.execute(
        select(CronNotificationLog.id).where(
            CronNotificationLog.user_id == user_id,
            CronNotificationLog.kind == kind,
            CronNotificationLog.dedupe_key == dedupe_key,
        )
    )).scalar_one_or_none()
    if existing is not None:
        return False

    log = CronNotificationLog(
        user_id=user_id,
        kind=kind,
        dedupe_key=dedupe_key,
    )
    session.add(log)
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        return False

    try:
        await bot.send_message(
            telegram_id,
            text,
            parse_mode="HTML",
            reply_markup=reply_markup,
        )
    except Exception as e:
        logger.warning(f"Cron notification {kind} to {telegram_id} failed: {e}")
        await session.delete(log)
        await session.commit()
        return False

    return True


async def send_daily_reward_notifications(now: datetime | None = None) -> int:
    """Напоминает об ежедневке неполучившим награду."""
    current = now or datetime.utcnow()
    today = current.date()

    async with AsyncSessionLocal() as session:
        recipients = (await session.execute(
            select(User.id, User.telegram_id)
            .outerjoin(
                DailyReward,
                and_(
                    DailyReward.user_id == User.id,
                    DailyReward.reward_date == today,
                ),
            )
            .where(
                DailyReward.id.is_(None),
                User.is_banned.is_(False),
            )
        )).all()

        sent = 0
        for user_id, telegram_id in recipients:
            if await _send_notification(
                session,
                user_id,
                telegram_id,
                "daily_reward",
                today.isoformat(),
                DAILY_REWARD_MESSAGE,
                get_daily_reward_notification_keyboard(),
            ):
                sent += 1
        return sent


async def send_plus_daily_case_notifications(now: datetime | None = None) -> int:
    """Напоминает активным Indy+ о кейсе."""
    current = now or datetime.utcnow()
    start_of_today = datetime.combine(current.date(), time.min)

    async with AsyncSessionLocal() as session:
        recipients = (await session.execute(
            select(User.id, User.telegram_id).where(
                User.plus_tier == "indy_plus",
                User.plus_expires_at > current,
                User.is_banned.is_(False),
                or_(
                    User.last_plus_case_at.is_(None),
                    User.last_plus_case_at < start_of_today,
                ),
            )
        )).all()

        sent = 0
        for user_id, telegram_id in recipients:
            if await _send_notification(
                session,
                user_id,
                telegram_id,
                "plus_daily_case",
                current.date().isoformat(),
                PLUS_DAILY_CASE_MESSAGE,
                get_plus_case_notification_keyboard(),
            ):
                sent += 1
        return sent


async def send_inactivity_notifications(now: datetime | None = None) -> int:
    """Напоминает после трёх дней без визитов."""
    current = now or datetime.utcnow()
    cutoff = current - timedelta(days=INACTIVITY_DAYS)

    async with AsyncSessionLocal() as session:
        recipients = (await session.execute(
            select(User.id, User.telegram_id, User.last_seen_at).where(
                User.last_seen_at <= cutoff,
                User.is_banned.is_(False),
            )
        )).all()

        sent = 0
        for user_id, telegram_id, last_seen_at in recipients:
            if last_seen_at is None:
                continue
            if await _send_notification(
                session,
                user_id,
                telegram_id,
                "inactivity",
                last_seen_at.isoformat(),
                INACTIVITY_MESSAGE,
                get_inactivity_notification_keyboard(),
            ):
                sent += 1
        return sent


async def daily_reward_notification_task() -> None:
    """Проверяет ежедневную награду."""
    while True:
        await asyncio.sleep(NOTIFICATION_CHECK_SECONDS)
        try:
            sent = await send_daily_reward_notifications()
            if sent:
                logger.info(f"📅 Daily reward notifications: {sent}")
        except Exception as e:
            logger.error(f"daily_reward_notification: {e}")


async def plus_daily_case_notification_task() -> None:
    """Проверяет доступность ежедневного кейса Indy+."""
    while True:
        await asyncio.sleep(NOTIFICATION_CHECK_SECONDS)
        try:
            sent = await send_plus_daily_case_notifications()
            if sent:
                logger.info(f"🎁 Plus daily case notifications: {sent}")
        except Exception as e:
            logger.error(f"plus_daily_case_notification: {e}")


async def inactivity_notification_task() -> None:
    """Напоминает игрокам, которые долго не заходили."""
    while True:
        await asyncio.sleep(NOTIFICATION_CHECK_SECONDS)
        try:
            sent = await send_inactivity_notifications()
            if sent:
                logger.info(f"🥺 Inactivity notifications: {sent}")
        except Exception as e:
            logger.error(f"inactivity_notification: {e}")
