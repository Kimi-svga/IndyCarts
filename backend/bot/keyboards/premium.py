"""Клавиатуры премиум-магазина."""

from aiogram.filters.callback_data import CallbackData
from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from backend.bot.keyboards.shop import ShopMenu


class PremiumMenu(CallbackData, prefix="prem"):
    action: str
    item_id: int = 0


def get_premium_menu(items: list, gems: int) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    for item in items:
        b.button(
            text=f"{item.icon} {item.name} — {item.price} 💎",
            callback_data=PremiumMenu(action="buy", item_id=item.id).pack(),
        )
    b.button(text=f"💎 У тебя: {gems}", callback_data="noop")
    b.button(text="💰 Купить гемы", callback_data=ShopMenu(action="buy_gems"))
    b.button(text="🔙 Назад", callback_data=ShopMenu(action="back_to_shop"))
    b.adjust(1)
    return b.as_markup()
