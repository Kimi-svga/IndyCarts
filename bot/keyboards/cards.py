"""Клавиатуры карт: меню, фильтр, слияние, хранилище."""

from aiogram.filters.callback_data import CallbackData
from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from bot.keyboards.main import MainMenu


class CardsMenu(CallbackData, prefix="cards"):
    """Меню карт."""
    action: str
    index: int = 0


class CardsFilter(CallbackData, prefix="cflt"):
    """Фильтр по редкости."""
    rarity: str


def get_cards_menu() -> InlineKeyboardMarkup:
    """Меню карт: коллекция, дроп, прогресс, тираж, хранилище, слияние, топ редких, крафт."""
    b = InlineKeyboardBuilder()
    b.button(text="🃏 Моя коллекция", callback_data=CardsMenu(action="my"))
    b.button(text="🎴 Дроп", callback_data=CardsMenu(action="drop"))
    b.button(text="🎴 Дроп ×10", callback_data=CardsMenu(action="drop10"))
    
    # Новые фичи
    b.button(text="📊 Прогресс коллекции", callback_data=CardsMenu(action="progress"))
    b.button(text="📜 Ограниченный тираж", callback_data=CardsMenu(action="limited"))
    b.button(text="📦 Хранилище", callback_data=CardsMenu(action="storage"))
    
    b.button(text="🏆 Топ редких", callback_data=CardsMenu(action="rarest"))
    b.button(text="🔀 Слияние", callback_data=CardsMenu(action="merge"))
    b.button(text="🛠 Крафт карт", callback_data=CardsMenu(action="craft"))
    b.button(text="🔙 Назад", callback_data=MainMenu(action="back"))
    b.adjust(1)
    return b.as_markup()


def get_filter_menu() -> InlineKeyboardMarkup:
    """Фильтр коллекции по редкости."""
    b = InlineKeyboardBuilder()
    b.button(text="🔵 Basic", callback_data=CardsFilter(rarity="basic"))
    b.button(text="🟢 Rare", callback_data=CardsFilter(rarity="rare"))
    b.button(text="🟣 Epic", callback_data=CardsFilter(rarity="epic"))
    b.button(text="🟠 Mythic", callback_data=CardsFilter(rarity="mythic"))
    b.button(text="🟡 Legendary", callback_data=CardsFilter(rarity="legendary"))
    b.button(text="🔴 Limited", callback_data=CardsFilter(rarity="limited"))
    b.button(text="⭐ Season", callback_data=CardsFilter(rarity="season"))
    b.button(text="📊 Все", callback_data=CardsFilter(rarity="all"))
    b.button(text="🔙 Назад", callback_data=CardsMenu(action="back_to_cards"))
    b.adjust(3, 3, 2, 1)
    return b.as_markup()


def get_merge_menu() -> InlineKeyboardMarkup:
    """Меню слияния."""
    b = InlineKeyboardBuilder()
    b.button(text="🔵 Basic ×3 → Rare", callback_data="mg_basic")
    b.button(text="🟢 Rare ×3 → Epic", callback_data="mg_rare")
    b.button(text="🟣 Epic ×3 → Mythic", callback_data="mg_epic")
    b.button(text="🟠 Mythic ×3 → Legendary", callback_data="mg_mythic")
    b.button(text="🟡 Legendary ×3 → Limited (20%)", callback_data="mg_legendary")
    b.button(text="🔙 Назад", callback_data=CardsMenu(action="back_to_cards"))
    b.adjust(1)
    return b.as_markup()
