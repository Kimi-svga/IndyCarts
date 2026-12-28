"""IndyCarts API package."""

from fastapi import APIRouter

from backend.api import (
    admin,
    auction,
    auth,
    bank,
    cards,
    clans,
    config,
    garage,
    health,
    market,
    notifications,
    plus,
    pvp,
    rating,
    ref,
    shop,
    users,
    winter,
)
from backend.api.common import get_current_user, verify_init_data

router = APIRouter()

for module in (
    admin,
    auction,
    auth,
    bank,
    cards,
    clans,
    config,
    garage,
    health,
    market,
    notifications,
    plus,
    pvp,
    rating,
    ref,
    shop,
    users,
    winter,
):
    router.include_router(module.router)

__all__ = ["router", "get_current_user", "verify_init_data"]
