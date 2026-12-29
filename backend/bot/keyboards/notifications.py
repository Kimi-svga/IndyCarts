"""Inline-кнопки для push-уведомлений бота."""

from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from backend.bot.keyboards.main import MainMenu


def get_daily_reward_notification_keyboard() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(
        text="🎁 Забрать ежедневку",
        callback_data=MainMenu(action="daily").pack(),
    )
    b.button(
        text="🔙 В главное меню",
        callback_data=MainMenu(action="back").pack(),
    )
    b.adjust(1)
    return b.as_markup()


def get_plus_case_notification_keyboard() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="🎁 Открыть кейс Indy+", callback_data="plus_daily_case")
    b.button(text="💎 Открыть Indy+", callback_data="plus_menu")
    b.button(
        text="🔙 В главное меню",
        callback_data=MainMenu(action="back").pack(),
    )
    b.adjust(1)
    return b.as_markup()


def get_inactivity_notification_keyboard() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(
        text="📅 Забрать ежедневку",
        callback_data=MainMenu(action="daily").pack(),
    )
    b.button(
        text="🚀 Вернуться в игру",
        callback_data=MainMenu(action="back").pack(),
    )
    b.adjust(1)
    return b.as_markup()
