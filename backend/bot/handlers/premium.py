"""Хендлер смены никнейма (из премиум-магазина)."""

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message
from sqlalchemy import select

from backend.db.models import User
from backend.db.session import AsyncSessionLocal

router = Router()


class PremiumState(StatesGroup):
    waiting_nickname = State()


@router.message(PremiumState.waiting_nickname, F.text)
async def handle_nickname(message: Message, state: FSMContext) -> None:
    new_nick = message.text.strip()
    norm = new_nick.lower()

    # 1. Проверка формата
    if len(norm) < 3 or len(norm) > 20:
        return await message.answer(
            "❌ <b>Ник слишком короткий или длинный</b>\n\n"
            "Ник должен быть от 3 до 20 символов.\n"
            "Попробуй ещё раз:",
            parse_mode="HTML",
        )

    async with AsyncSessionLocal() as session:
        # 2. Проверка, не занят ли ник
        existing = (await session.execute(
            select(User).where(User.username_normalized == norm)
        )).scalar_one_or_none()

        if existing:
            return await message.answer(
                f"❌ <b>Ник «{new_nick}» уже занят</b>\n\n"
                "Придумай другой вариант и отправь его снова:",
                parse_mode="HTML",
            )

        # 3. Меняем ник
        user = (await session.execute(
            select(User).where(User.telegram_id == message.from_user.id)
        )).scalar_one_or_none()

        if not user:
            return

        old_nick = user.username
        user.username = new_nick
        user.username_normalized = norm
        await session.commit()

    await state.clear()

    # 4. Красивое подтверждение
    await message.answer(
        f"✨ <b>Никнейм успешно изменён!</b>\n\n"
        f"📜 Было: <code>@{old_nick}</code>\n"
        f"✨ Стало: <code>@{new_nick}</code>\n\n"
        f"Теперь тебя зовут <b>{new_nick}</b>. Удачи на трассе! 🏁",
        parse_mode="HTML",
    )
