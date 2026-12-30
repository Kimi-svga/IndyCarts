"""Telegram dispatcher, middleware and router registration."""

from aiogram import Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from backend.bot.handlers import (
    admin, admin_badges, admin_bans, admin_broadcast, admin_cards, admin_titles, admin_tools,
    admin_events, alt, auction, bank, cards, clan, craft, daily, dice, friends, group, help, market, menu, plus,
    profile, promo, pvp, rating, ref, roles, shop, start, stats,
    support, support_panel, trade, admin_winter, premium, admin_gems,
    health,
)
from backend.bot.middlewares.ban import BanMiddleware
from backend.bot.middlewares.callback import CallbackAnswerMiddleware
from backend.bot.middlewares.last_seen import LastSeenMiddleware
from backend.bot.middlewares.logger import LoggingMiddleware
from backend.bot.middlewares.user import UserMiddleware
from backend.core.logger import setup_logger


logger = setup_logger()

storage = MemoryStorage()
dp = Dispatcher(storage=storage)

# ─── MIDDLEWARE ───
dp.message.middleware(LoggingMiddleware())
dp.message.middleware(UserMiddleware())
dp.message.middleware(LastSeenMiddleware())
dp.message.middleware(BanMiddleware())

dp.callback_query.middleware(CallbackAnswerMiddleware())
dp.callback_query.middleware(LoggingMiddleware())
dp.callback_query.middleware(UserMiddleware())
dp.callback_query.middleware(LastSeenMiddleware())
dp.callback_query.middleware(BanMiddleware())

# ─── РОУТЕРЫ ───
for r in (
    start, profile, cards, daily, market, pvp,
    bank, rating, promo, admin, admin_bans, admin_tools,
    admin_broadcast, admin_cards, roles, shop, ref, stats,
    plus,
    support, support_panel, help, health,
    friends, trade, auction,
    menu,
    clan,
    dice,
    group,
    admin_titles,
    craft,
    admin_badges,
    alt,
    admin_winter,
    premium,
    admin_gems,
    admin_events,
):
    dp.include_router(r.router)
