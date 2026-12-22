"""Клавиатура профиля."""

from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from backend.bot.keyboards.friends import FriendsMenu
from backend.bot.keyboards.main import MainMenu


def get_profile_menu(friends_count: int = 0, incoming: int = 0) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()

    friends_text = f"👥 Друзья ({friends_count})"
    if incoming > 0:
        friends_text += f" · 📥{incoming}"

    b.button(text="🎴 Мои карты", callback_data=MainMenu(action="cards"))
    b.button(text=friends_text, callback_data=FriendsMenu(action="menu").pack())
    
    # 👇 ДОБАВЛЕНА КНОПКА ПРОМОКОДА
    b.button(text="🎁 Ввести промокод", callback_data="enter_promo")
    
    b.button(text="🔙 Назад", callback_data=MainMenu(action="back"))
    b.adjust(1)
    return b.as_markup()
