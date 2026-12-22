"""Клавиатуры магазина."""

from aiogram.filters.callback_data import CallbackData
from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from backend.bot.keyboards.main import MainMenu


class ShopMenu(CallbackData, prefix="shop"):
    action: str
    amount: int = 0


class WinterShopMenu(CallbackData, prefix="winter_shop"):
    action: str
    item_id: int = 0


def get_shop_menu() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="🎴 Попытки", callback_data=ShopMenu(action="attempts"))
    b.button(text="💎 Премиум", callback_data=ShopMenu(action="premium"))
    b.button(text="🎄 Зимний магазин", callback_data=ShopMenu(action="winter"))
    b.button(text="🔙 Назад", callback_data=MainMenu(action="back"))
    b.adjust(1)
    return b.as_markup()


def get_winter_shop_menu(items: list, snowflakes: int) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    for item in items:
        icon = item.icon or "🎁"
        card_text = f" 🃏" if item.card_id else ""
        b.button(
            text=f"{icon} {item.name}{card_text} — {item.price} ❄️",
            callback_data=WinterShopMenu(action="buy", item_id=item.id),
        )
    b.button(text="🔙 Назад в магазин", callback_data=ShopMenu(action="back_to_shop"))
    b.adjust(1)
    return b.as_markup()


def get_attempts_menu() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="2 попытки — 100 монет", callback_data=ShopMenu(action="buy", amount=2))
    b.button(text="5 попыток — 250 монет", callback_data=ShopMenu(action="buy", amount=5))
    b.button(text="10 попыток — 500 монет", callback_data=ShopMenu(action="buy", amount=10))
    b.button(text="🔙 Назад", callback_data=ShopMenu(action="back_to_shop"))
    b.adjust(1)
    return b.as_markup()


def get_gems_menu() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="50 💎 — 40 ⭐", callback_data="gems:50")
    b.button(text="100 💎 — 75 ⭐", callback_data="gems:100")
    b.button(text="250 💎 — 175 ⭐", callback_data="gems:250")
    b.button(text="🔙 Назад", callback_data=ShopMenu(action="premium"))
    b.adjust(1)
    return b.as_markup()
