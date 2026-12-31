"""Промокоды."""

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message, CallbackQuery

from backend.bot.utils.stable import safe_answer, safe_render
from backend.db.session import AsyncSessionLocal
from backend.services.promo import PromoError, activate_promo

router = Router()


class PromoState(StatesGroup):
    """Ожидание кода."""
    waiting_for_code = State()


@router.message(Command("promo"))
async def cmd_promo(message: Message, state: FSMContext) -> None:
    """Запрашивает код через команду."""
    await message.answer("🎁 Введи промокод:")
    await state.set_state(PromoState.waiting_for_code)


@router.callback_query(F.data == "enter_promo")
async def cb_promo_enter(query: CallbackQuery, state: FSMContext) -> None:
    """Запрашивает код через кнопку в профиле."""
    await safe_answer(query)
    await state.set_state(PromoState.waiting_for_code)
    await safe_render(
        query,
        "🎁 <b>Введи промокод</b>\n\nОтправь его мне одним сообщением в чат:",
    )


@router.message(PromoState.waiting_for_code)
async def check_promo(message: Message, state: FSMContext) -> None:
    """Проверяет и активирует промокод."""
    code = (message.text or "").strip().upper()
    await state.clear()

    try:
        async with AsyncSessionLocal() as session:
            result = await activate_promo(session, message.from_user.id, code)
    except PromoError as error:
        await message.answer(str(error))
        return

    card_text = f"\n🎴 + {result['card_name']}" if result["card_name"] else ""
    await message.answer(
        f"✅ Активирован!\n💰 +{result['money']}\n"
        f"🎴 +{result['attempts']}{card_text}"
    )
