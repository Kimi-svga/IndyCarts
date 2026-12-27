"""Клавиатура админ-панели."""

from aiogram.filters.callback_data import CallbackData
from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from backend.bot.keyboards.main import MainMenu


class AdminMenu(CallbackData, prefix="admin"):
    """Меню админа."""
    action: str


def get_admin_menu() -> InlineKeyboardMarkup:
    """Админ-меню."""
    b = InlineKeyboardBuilder()
    b.button(text="🃏 Добавить карту", callback_data=AdminMenu(action="add_card"))
    b.button(text="✏️ Редактор карт", callback_data=AdminMenu(action="edit_cards"))
    b.button(text="🎁 Создать промокод", callback_data=AdminMenu(action="add_promo"))
    b.button(text="🏆 Награды топ", callback_data=AdminMenu(action="rewards"))
    b.button(text="📨 Рассылка", callback_data=AdminMenu(action="broadcast"))
    b.button(text="🎪 Ивенты", callback_data=AdminMenu(action="events"))
    b.button(text="📊 Статистика", callback_data=AdminMenu(action="stats"))
    b.button(text="🔙 Назад", callback_data=MainMenu(action="back"))
    b.adjust(1)
    return b.as_markup()


def get_events_menu(
    shop_discount: int,
    market_discount: int,
    plus_discount: int,
    attempts_limit: int,
) -> InlineKeyboardMarkup:
    """Строит клавиатуру настроек ивентов."""
    b = InlineKeyboardBuilder()
    b.button(
        text=f"🛒 Магазин: −{shop_discount}%",
        callback_data=AdminMenu(action="event_shop"),
    )
    b.button(
        text=f"💹 Биржа: −{market_discount}%",
        callback_data=AdminMenu(action="event_market"),
    )
    b.button(
        text=f"💎 Indy+: −{plus_discount}%",
        callback_data=AdminMenu(action="event_plus"),
    )
    b.button(
        text=f"🎴 Лимит попыток: {attempts_limit}",
        callback_data=AdminMenu(action="event_attempts_limit"),
    )
    b.button(text="🔙 В админку", callback_data=AdminMenu(action="events_back"))
    b.adjust(1)
    return b.as_markup()
