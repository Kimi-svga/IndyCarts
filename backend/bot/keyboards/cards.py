"""Клавиатуры карт: меню, подменю, фильтры, слияние, хранилище."""

from aiogram.filters.callback_data import CallbackData
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder
from typing import List

from backend.bot.keyboards.main import MainMenu
from backend.core.constants import RARITY_EMOJI, RARITY_NAMES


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
    b.button(text="🃏 Коллекция", callback_data=CardsMenu(action="my"))
    b.button(text="📦 Хранилище", callback_data=CardsMenu(action="storage"))
    b.button(text="🔙", callback_data=CardsMenu(action="back_to_cards"))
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
    """Меню фильтров с явными фиксированными рядами."""
    rarity_buttons = []
    for rarity in ("basic", "rare", "epic", "mythic", "legendary", "limited", "season"):
        emoji = RARITY_EMOJI.get(rarity, "⚪")
        name = RARITY_NAMES.get(rarity, rarity)
        label = f"{emoji} {name}" if len(name) <= 7 else emoji
        rarity_buttons.append(InlineKeyboardButton(
            text=label,
            callback_data=CardsFilter(rarity=rarity).pack(),
        ))

    rows = [rarity_buttons[index:index + 3] for index in range(0, len(rarity_buttons), 3)]

    if teams:
        team_buttons = [
            InlineKeyboardButton(
                text=f"🏎 {team[:16]}{'…' if len(team) > 16 else ''}",
                callback_data=CardsFilter(team=team).pack(),
            )
            for team in teams[:10]
        ]
        rows.extend(team_buttons[index:index + 2] for index in range(0, len(team_buttons), 2))

    rows.append([
        InlineKeyboardButton(
            text="📊×2",
            callback_data=CardsFilter(show_dupes=True).pack(),
        ),
        InlineKeyboardButton(
            text="🔄",
            callback_data=CardsFilter(rarity="all").pack(),
        ),
        InlineKeyboardButton(
            text="🔙",
            callback_data=CardsMenu(action="my").pack(),
        ),
    ])
    return InlineKeyboardMarkup(inline_keyboard=rows)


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
