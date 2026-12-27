"""Admin-раздел глобальных event-скидок и лимитов."""

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder

from backend.bot.keyboards.admin import AdminMenu, get_admin_menu, get_events_menu
from backend.bot.utils.decorators import require_admin
from backend.bot.utils.stable import safe_answer, safe_render
from backend.core.config import settings
from backend.db.models import EventSettings
from backend.db.session import AsyncSessionLocal
from backend.services.events import (
    get_event_settings,
    get_shop_attempts_limit,
    update_event_settings,
)

router = Router()


class EventSettingsState(StatesGroup):
    shop_discount = State()
    market_discount = State()
    plus_discount = State()
    attempts_limit = State()


_EVENT_EDITORS = {
    "event_shop": (
        EventSettingsState.shop_discount,
        "shop_discount_percent",
        "Скидка в магазине",
    ),
    "event_market": (
        EventSettingsState.market_discount,
        "market_discount_percent",
        "Скидка на бирже",
    ),
    "event_plus": (
        EventSettingsState.plus_discount,
        "plus_discount_percent",
        "Скидка Indy+",
    ),
    "event_attempts_limit": (
        EventSettingsState.attempts_limit,
        "shop_attempts_limit",
        "Лимит попыток в магазине",
    ),
}


def _events_text(event: EventSettings) -> str:
    return (
        "🎪 <b>Ивенты</b>\n\n"
        f"🛒 Магазин: <b>−{event.shop_discount_percent}%</b>\n"
        f"💹 Биржа: <b>−{event.market_discount_percent}%</b>\n"
        f"💎 Indy+: <b>−{event.plus_discount_percent}%</b>\n"
        f"🎴 Лимит попыток: <b>{get_shop_attempts_limit(event)}</b>\n\n"
        "0% отключает скидку. Лимит не может быть ниже базового."
    )


def _events_keyboard(event: EventSettings) -> InlineKeyboardMarkup:
    return get_events_menu(
        event.shop_discount_percent,
        event.market_discount_percent,
        event.plus_discount_percent,
        get_shop_attempts_limit(event),
    )


def _back_to_events_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(
        text="🔙 К ивентам",
        callback_data=AdminMenu(action="events"),
    )
    return builder.as_markup()


@router.callback_query(AdminMenu.filter(F.action == "events"))
@require_admin
async def cb_events(query: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await safe_answer(query)
    async with AsyncSessionLocal() as session:
        event = await get_event_settings(session)
        text = _events_text(event)
        markup = _events_keyboard(event)
    await safe_render(query, text, markup)


@router.callback_query(AdminMenu.filter(F.action == "events_back"))
@require_admin
async def cb_events_back(query: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await safe_answer(query)
    await safe_render(query, "👑 <b>Панель P4/9</b>", get_admin_menu())


@router.callback_query(AdminMenu.filter(F.action.in_(list(_EVENT_EDITORS))))
@require_admin
async def cb_event_edit(
    query: CallbackQuery,
    callback_data: AdminMenu,
    state: FSMContext,
) -> None:
    await safe_answer(query)
    next_state, field, title = _EVENT_EDITORS[callback_data.action]
    async with AsyncSessionLocal() as session:
        event = await get_event_settings(session)
        current = (
            get_shop_attempts_limit(event)
            if field == "shop_attempts_limit"
            else getattr(event, field)
        )

    await state.set_state(next_state)
    hint = (
        f"Введи число от {settings.MAX_ATTEMPTS_PER_DAY} и выше."
        if field == "shop_attempts_limit"
        else "Введи целое число от 0 до 100. 0 — без скидки."
    )
    await safe_render(
        query,
        f"✏️ <b>{title}</b>\n\nТекущее значение: <b>{current}</b>\n\n{hint}",
        _back_to_events_keyboard(),
    )


async def _save_event_value(
    message: Message,
    state: FSMContext,
    field: str,
    title: str,
) -> None:
    if not message.text:
        await message.answer("❌ Отправь числовое значение.")
        return

    try:
        value = int(message.text.strip())
    except ValueError:
        await message.answer("❌ Нужно целое число. Попробуй ещё раз.")
        return

    if field != "shop_attempts_limit" and not 0 <= value <= 100:
        await message.answer("❌ Скидка должна быть от 0 до 100%.")
        return
    if field == "shop_attempts_limit" and value < settings.MAX_ATTEMPTS_PER_DAY:
        await message.answer(
            f"❌ Лимит не может быть ниже {settings.MAX_ATTEMPTS_PER_DAY}."
        )
        return

    try:
        async with AsyncSessionLocal() as session:
            event = await update_event_settings(session, **{field: value})
            text = _events_text(event)
            markup = _events_keyboard(event)
    except ValueError as e:
        await message.answer(f"❌ {e}")
        return

    await state.clear()
    await message.answer(
        f"✅ <b>{title}</b> обновлён.\n\n{text}",
        reply_markup=markup,
        parse_mode="HTML",
    )


@router.message(EventSettingsState.shop_discount)
@require_admin
async def save_shop_discount(message: Message, state: FSMContext) -> None:
    await _save_event_value(
        message,
        state,
        "shop_discount_percent",
        "Скидка в магазине",
    )


@router.message(EventSettingsState.market_discount)
@require_admin
async def save_market_discount(message: Message, state: FSMContext) -> None:
    await _save_event_value(
        message,
        state,
        "market_discount_percent",
        "Скидка на бирже",
    )


@router.message(EventSettingsState.plus_discount)
@require_admin
async def save_plus_discount(message: Message, state: FSMContext) -> None:
    await _save_event_value(
        message,
        state,
        "plus_discount_percent",
        "Скидка Indy+",
    )


@router.message(EventSettingsState.attempts_limit)
@require_admin
async def save_attempts_limit(message: Message, state: FSMContext) -> None:
    await _save_event_value(
        message,
        state,
        "shop_attempts_limit",
        "Лимит попыток в магазине",
    )
