"""Background task package."""

from backend.indycarts.tasks.registry import (
    BackgroundTaskRegistry,
)
from backend.indycarts.tasks.cards import (
    cursed_cards_task,
    save_prices_task,
    market_task,
)
from backend.indycarts.tasks.bank import (
    loan_check_task,
    subscription_check_task,
    plus_monthly_rewards_task,
)
from backend.indycarts.tasks.pvp import (
    pvp_season_task,
    pvp_timeout_task,
)
from backend.indycarts.tasks.auction import (
    auction_close_task,
)
from backend.indycarts.tasks.stats import (
    daily_stats_task,
    ban_expire_task,
    tickets_auto_close_task,
)
from backend.indycarts.tasks.clans import (
    clan_invites_expire_task,
    clan_weekly_reset_task,
)
from backend.indycarts.tasks.notifications import (
    daily_reward_notification_task,
    inactivity_notification_task,
    plus_daily_case_notification_task,
)

__all__ = [
    "BackgroundTaskRegistry",
    "cursed_cards_task",
    "save_prices_task",
    "market_task",
    "loan_check_task",
    "subscription_check_task",
    "plus_monthly_rewards_task",
    "pvp_season_task",
    "pvp_timeout_task",
    "auction_close_task",
    "daily_stats_task",
    "ban_expire_task",
    "tickets_auto_close_task",
    "clan_invites_expire_task",
    "clan_weekly_reset_task",
    "daily_reward_notification_task",
    "inactivity_notification_task",
    "plus_daily_case_notification_task",
]
