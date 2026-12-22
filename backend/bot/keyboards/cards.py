"""Клавиатуры карт: меню, подменю, фильтры, слияние, хранилище."""

from aiogram.filters.callback_data import CallbackData
from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder
from typing import List

from backend.bot.keyboards.main import MainMenu


class CardsMenu(CallbackData, prefix="cards"):
    action: str
    index: int = 0


class CardsFilter(CallbackData, prefix="cflt"):
    rarity: str = "all"
    team: str = ""
    show_dupes: bool = False


def get_cards_menu() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="🃏 Моя коллекция", callback_data=CardsMenu(action="menu_collection"))
    b.button(text="🎴 Дроп", callback_data=CardsMenu(action="menu_drop"))
    b.button(text="🛠 Крафт и Слияние", callback_data=CardsMenu(action="menu_craft"))
    b.button(text="🏆 Рейтинги и Топы", callback_data=CardsMenu(action="menu_stats"))
    b.button(text="🔙 Назад", callback_data=MainMenu(action="back"))
    b.adjust(1)
    return b.as_markup()


def get_collection_menu() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="🃏 Смотреть коллекцию", callback_data=CardsMenu(action="my"))
    b.button(text="📦 Хранилище", callback_data=CardsMenu(action="storage"))
    b.button(text="🔙 Назад", callback_data=CardsMenu(action="back_to_cards"))
    b.adjust(1)
    return b.as_markup()


def get_drop_menu() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="🎴 Дроп 1 карта", callback_data=CardsMenu(action="drop"))
    b.button(text="🎴 Дроп 10 карт", callback_data=CardsMenu(action="drop10"))
    b.button(text="🔙 Назад", callback_data=CardsMenu(action="back_to_cards"))
    b.adjust(1)
    return b.as_markup()


def get_craft_menu() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="🔀 Слияние (3→1)", callback_data=CardsMenu(action="merge"))
    b.button(text="🔙 Назад", callback_data=CardsMenu(action="back_to_cards"))
    b.adjust(1)
    return b.as_markup()


def get_stats_menu() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="📊 Прогресс коллекции", callback_data=CardsMenu(action="progress"))
    b.button(text="📜 Ограниченный тираж", callback_data=CardsMenu(action="limited"))
    b.button(text="🏆 Топ редких карт", callback_data=CardsMenu(action="rarest"))
    b.button(text="🔙 Назад", callback_data=CardsMenu(action="back_to_cards"))
    b.adjust(1)
    return b.as_markup()


def get_filter_menu(teams: List[str] = None) -> InlineKeyboardMarkup:
    """Меню фильтров. teams - список команд из БД."""
    b = InlineKeyboardBuilder()
    
    # Редкости
    b.button(text="🔵 Basic", callback_data=CardsFilter(rarity="basic").pack())
    b.button(text="🟢 Rare", callback_data=CardsFilter(rarity="rare").pack())
    b.button(text="🟣 Epic", callback_data=CardsFilter(rarity="epic").pack())
    b.button(text="🟠 Mythic", callback_data=CardsFilter(rarity="mythic").pack())
    b.button(text="🟡 Legendary", callback_data=CardsFilter(rarity="legendary").pack())
    b.button(text="🔴 Limited", callback_data=CardsFilter(rarity="limited").pack())
    b.button(text="⭐ Season", callback_data=CardsFilter(rarity="season").pack())
    b.adjust(3, 3, 1)
    
    # Команды из БД (если переданы)
    if teams:
        for team in teams[:10]:  # Ограничиваем 10 командами, чтобы не было каши
            b.button(text=f"🏎 {team}", callback_data=CardsFilter(team=team).pack())
        b.adjust(2) # Выравниваем команды по 2 в ряд
    
    # Дубли и сброс
    b.button(text="📊 Только дубли", callback_data=CardsFilter(show_dupes=True).pack())
    b.button(text="🔄 Сбросить", callback_data=CardsFilter(rarity="all").pack())
    b.button(text="🔙 Назад", callback_data=CardsMenu(action="my"))
    b.adjust(2, 1, 1)
    
    return b.as_markup()


def get_merge_menu() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="🔵 Basic ×3 → Rare", callback_data="mg_basic")
    b.button(text="🟢 Rare ×3 → Epic", callback_data="mg_rare")
    b.button(text="🟣 Epic ×3 → Mythic", callback_data="mg_epic")
    b.button(text="🟠 Mythic ×3 → Legendary", callback_data="mg_mythic")
    b.button(text="🟡 Legendary ×3 → Limited (20%)", callback_data="mg_legendary")
    b.button(text="🔙 Назад", callback_data=CardsMenu(action="menu_craft"))
    b.adjust(1)
    return b.as_markup() 
