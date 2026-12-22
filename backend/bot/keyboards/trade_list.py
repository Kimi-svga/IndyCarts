"""Клавиатуры меню «🔄 Обмены»."""

from aiogram.filters.callback_data import CallbackData
from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from backend.bot.keyboards.main import MainMenu


class TradeList(CallbackData, prefix="trl"):
    action: str
    trade_id: int = 0


def get_trades_hub(incoming: int, outgoing: int) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text=f"📥 Входящие ({incoming})", callback_data=TradeList(action="in").pack())
    b.button(text=f"📤 Исходящие ({outgoing})", callback_data=TradeList(action="out").pack())
    b.button(text="➕ Создать обмен", callback_data=TradeList(action="new").pack())
    b.button(text="🔙 Меню", callback_data=MainMenu(action="back"))
    b.adjust(1)
    return b.as_markup()


def get_back_to_trades() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="🔙 К обменам", callback_data=TradeList(action="hub").pack())
    b.adjust(1)
    return b.as_markup()
