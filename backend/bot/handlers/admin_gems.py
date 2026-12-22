"""Админ-команды для управления Indy Gems."""

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from sqlalchemy import select

from backend.bot.utils.decorators import check_role
from backend.core.logger import setup_logger
from backend.db.models import User
from backend.db.session import AsyncSessionLocal

router = Router()
logger = setup_logger()


async def _find_user(session, username: str) -> User | None:
    target = username.lstrip("@").lower()
    return (await session.execute(
        select(User).where(User.username_normalized == target)
    )).scalar_one_or_none()


@router.message(Command("setgems"))
async def cmd_setgems(message: Message) -> None:
    """Выдать N гемов игроку. Формат: /setgems @user N"""
    if not await check_role(message.from_user.id, "admin"):
        return

    parts = message.text.split()
    if len(parts) < 3:
        return await message.answer(
            "Формат: <code>/setgems @username N</code>",
            parse_mode="HTML",
        )

    target_username = parts[1]
    try:
        amount = int(parts[2])
        if amount < 0:
            raise ValueError
    except ValueError:
        return await message.answer("❌ Количество должно быть положительным числом")

    async with AsyncSessionLocal() as session:
        user = await _find_user(session, target_username)
        if user is None:
            return await message.answer(f"❌ Игрок @{target_username.lstrip('@')} не найден")

        old_gems = getattr(user, "indy_gems", 0)
        user.indy_gems = amount
        await session.commit()

        username = user.username
        target_tg = user.telegram_id

    await message.answer(
        f"✅ <b>Indy Gems обновлены</b>\n\n"
        f"👤 @{username}\n"
        f"💎 Было: {old_gems}\n"
        f"💎 Стало: <b>{amount}</b>",
        parse_mode="HTML",
    )

    try:
        await message.bot.send_message(
            target_tg,
            f"💎 <b>Твой баланс гемов обновлён</b>\n\n"
            f"Было: {old_gems}\n"
            f"Стало: <b>{amount}</b>",
            parse_mode="HTML",
        )
    except Exception:
        pass


@router.message(Command("resetgems"))
async def cmd_resetgems(message: Message) -> None:
    """Обнулить гемы игрока. Формат: /resetgems @user"""
    if not await check_role(message.from_user.id, "admin"):
        return

    parts = message.text.split()
    if len(parts) < 2:
        return await message.answer(
            "Формат: <code>/resetgems @username</code>",
            parse_mode="HTML",
        )

    target_username = parts[1]

    async with AsyncSessionLocal() as session:
        user = await _find_user(session, target_username)
        if user is None:
            return await message.answer(f"❌ Игрок @{target_username.lstrip('@')} не найден")

        old_gems = getattr(user, "indy_gems", 0)
        user.indy_gems = 0
        await session.commit()

        username = user.username
        target_tg = user.telegram_id

    await message.answer(
        f"✅ <b>Indy Gems сброшены</b>\n\n"
        f"👤 @{username}\n"
        f"💎 Было: {old_gems}\n"
        f"💎 Стало: <b>0</b>",
        parse_mode="HTML",
    )

    try:
        await message.bot.send_message(
            target_tg,
            f"💎 <b>Твои Indy Gems сброшены</b>\n\n"
            f"Было: {old_gems}\n"
            f"Стало: <b>0</b>",
            parse_mode="HTML",
        )
    except Exception:
        pass


@router.message(Command("checkgems"))
async def cmd_checkgems(message: Message) -> None:
    """Проверить баланс гемов игрока. Формат: /checkgems @user"""
    if not await check_role(message.from_user.id, "admin"):
        return

    parts = message.text.split()
    if len(parts) < 2:
        return await message.answer(
            "Формат: <code>/checkgems @username</code>",
            parse_mode="HTML",
        )

    target_username = parts[1]

    async with AsyncSessionLocal() as session:
        user = await _find_user(session, target_username)
        if user is None:
            return await message.answer(f"❌ Игрок @{target_username.lstrip('@')} не найден")

        gems = getattr(user, "indy_gems", 0)
        username = user.username
        telegram_id = user.telegram_id

    await message.answer(
        f"💎 <b>Баланс гемов</b>\n\n"
        f"👤 @{username}\n"
        f"🆔 <code>{telegram_id}</code>\n"
        f"💎 Гемы: <b>{gems}</b>",
        parse_mode="HTML",
) 
