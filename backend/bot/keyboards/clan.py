"""Клавиатуры для кланов (все меню в одном файле)."""

from aiogram.filters.callback_data import CallbackData
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder
from backend.bot.keyboards.main import MainMenu


class ClanMenu(CallbackData, prefix="clan"):
    action: str
    clan_id: int = 0
    user_id: int = 0
    index: int = 0
    invite_id: int = 0
    value: str = ""


def get_no_clan_menu(has_incoming_invites: bool = False) -> InlineKeyboardMarkup:
    """Меню, если игрок не в клане."""
    b = InlineKeyboardBuilder()
    if has_incoming_invites:
        b.button(text="📨 Приглашения", callback_data=ClanMenu(action="invites").pack())
    b.button(text="➕ Создать команду", callback_data=ClanMenu(action="create_start").pack())
    b.button(text="🔍 Найти клан", callback_data=ClanMenu(action="search").pack())
    b.button(text="📋 Каталог кланов", callback_data=ClanMenu(action="list").pack())
    b.button(text="🏎 Гараж", callback_data=ClanMenu(action="garage").pack())
    b.button(text="🔙 Назад", callback_data=MainMenu(action="back"))
    b.adjust(2, 1, 1, 1)
    return b.as_markup()


def get_clan_menu(role: str = "member", has_incoming_invites: bool = False) -> InlineKeyboardMarkup:
    """Главное меню клана."""
    b = InlineKeyboardBuilder()
    
    # Новые фичи
    b.button(text="🏆 Кубок конструкторов", callback_data=ClanMenu(action="cup").pack())
    b.button(text="📋 Суточная норма", callback_data=ClanMenu(action="daily").pack())
    
    # Старые фичи
    b.button(text="📊 Позиция в клане", callback_data=ClanMenu(action="leaderboard").pack())
    b.button(text="👥 Состав", callback_data=ClanMenu(action="members_view").pack())
    b.button(text="💰 Внести вклад", callback_data=ClanMenu(action="deposit").pack())
    b.button(text="🏎 Гараж", callback_data=ClanMenu(action="garage").pack())
    
    if role in ("leader", "officer"):
        b.button(text="⚙️ Управление", callback_data=ClanMenu(action="manage").pack())

    if has_incoming_invites:
        b.button(text="📨 Уведомления", callback_data=ClanMenu(action="invites").pack())
        
    b.button(text="🚪 Покинуть клан", callback_data=ClanMenu(action="leave").pack())
    b.button(text="🔙 В главное меню", callback_data=MainMenu(action="back"))
    b.adjust(2, 2, 2, 1, 1, 1)
    return b.as_markup()


def get_cup_menu() -> InlineKeyboardMarkup:
    """Меню Кубка Конструкторов."""
    b = InlineKeyboardBuilder()
    b.button(text="🌍 Топ кланов", callback_data=ClanMenu(action="cup_top").pack())
    b.button(text="🛡 Мой спонсор", callback_data=ClanMenu(action="sponsor").pack())
    b.button(text="🔙 Назад", callback_data=ClanMenu(action="menu").pack())
    b.adjust(2, 1)
    return b.as_markup()


def get_manage_menu(role: str) -> InlineKeyboardMarkup:
    """Меню управления кланом."""
    b = InlineKeyboardBuilder()
    b.button(text="📨 Пригласить", callback_data=ClanMenu(action="invite").pack())
    
    if role == "leader":
        b.button(text="⚙️ Настройки", callback_data=ClanMenu(action="settings").pack())
        b.button(text="🔧 Улучшения", callback_data=ClanMenu(action="upgrades").pack())
        b.button(text="💥 Распустить клан", callback_data=ClanMenu(action="disband").pack())
    b.button(text="🚀 Бусты", callback_data=ClanMenu(action="boosts").pack())
    b.button(text="🔙 Назад", callback_data=ClanMenu(action="menu").pack())
    b.adjust(1)
    return b.as_markup()


def get_create_cancel() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="🔙 Отмена", callback_data=ClanMenu(action="menu").pack())
    b.adjust(1)
    return b.as_markup()


def get_create_confirm() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="✅ Создать", callback_data=ClanMenu(action="create_confirm").pack())
    b.button(text="🔙 Отмена", callback_data=ClanMenu(action="menu").pack())
    b.adjust(2)
    return b.as_markup()


def get_search_cancel() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="🔙 Отмена", callback_data=ClanMenu(action="menu").pack())
    b.adjust(1)
    return b.as_markup()


def get_leave_confirm() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="🚪 Да, выйти", callback_data=ClanMenu(action="leave_confirm").pack())
    b.button(text="🔙 Отмена", callback_data=ClanMenu(action="menu").pack())
    b.adjust(2)
    return b.as_markup()


def get_disband_confirm() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="💥 Да, распустить", callback_data=ClanMenu(action="disband_confirm").pack())
    b.button(text="🔙 Отмена", callback_data=ClanMenu(action="manage").pack())
    b.adjust(2)
    return b.as_markup()


def get_kick_confirm(user_id: int) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="❌ Да, кикнуть", callback_data=ClanMenu(action="kick_confirm", user_id=user_id).pack())
    b.button(text="🔙 Отмена", callback_data=ClanMenu(action="manage").pack())
    b.adjust(2)
    return b.as_markup()


def get_invites_menu(invite_ids: list[int]) -> InlineKeyboardMarkup:
    keyboard = [
        [
            InlineKeyboardButton(
                text=f"✅ Принять #{invite_id}",
                callback_data=ClanMenu(action="accept_invite", invite_id=invite_id).pack(),
            ),
            InlineKeyboardButton(
                text=f"❌ Отклонить #{invite_id}",
                callback_data=ClanMenu(action="decline_invite", invite_id=invite_id).pack(),
            ),
        ]
        for invite_id in invite_ids
    ]
    keyboard.append([
        InlineKeyboardButton(
            text="🔙 Назад",
            callback_data=ClanMenu(action="menu").pack(),
        )
    ])
    return InlineKeyboardMarkup(inline_keyboard=keyboard)
