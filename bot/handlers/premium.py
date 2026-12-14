"""Хендлер смены никнейма (из премиум-магазина)."""

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message
from sqlalchemy import select

from db.models import User
from db.session import AsyncSessionLocal

router = Router()


class PremiumState(StatesGroup):
    waiting_nickname = State()


@router.message(PremiumState.waiting_nickname, F.text)
async def handle_nickname(message: Message, state: FSMContext) -> None:
    new_nick = message.text.strip()
    norm = new_nick.lower()

    if len(norm) < 3 or len(norm) > 20:
        return await message.answer("❌ Ник должен быть 3–20 символов")

    async with AsyncSessionLocal() as session:
        existing = (await session.execute(
            select(User).where(User.username_normalized == norm)
        )).scalar_one_or_none()

        if existing:
            return await message.answer("❌ Этот ник уже занят")

        user = (await session.execute(
            select(User).where(User.telegram_id == message.from_user.id)
        )).scalar_one_or_none()

        if not user:
            return

        user.username = new_nick
        user.username_normalized = norm
        await session.commit()

    await state.clear()
    await message.answer(f"✅ Твой новый ник: <b>{new_nick}</b>", parse_mode="HTML")
