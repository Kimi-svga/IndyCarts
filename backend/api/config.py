"""config API routes."""

from fastapi import APIRouter
from backend.core.constants import BAN_LEVELS, BAN_NAMES, BASE_PRICES, CLAN_LEVELS, DROP_CHANCES, LOAN_RATES, LOAN_TERMS, MERGE_RULES, PVP_TITLES, RARITIES, RARITY_EMOJI, RARITY_NAMES, ROLE_EMOJI, ROLE_LEVELS, ROLE_NAMES, TICKET_CATEGORIES, TRUST_DELTA, TRUST_RANKS

router = APIRouter(prefix="/api", tags=["api"])


@router.get("/config")
async def get_config():
    return {
        "rarities": RARITIES,
        "rarityNames": RARITY_NAMES,
        "rarityEmoji": RARITY_EMOJI,
        "basePrices": BASE_PRICES,
        "dropChances": DROP_CHANCES,
        "clanLevels": CLAN_LEVELS,
        "trustRanks": TRUST_RANKS,
        "trustDelta": TRUST_DELTA,
        "pvpTitles": PVP_TITLES,
        "loanRates": LOAN_RATES,
        "loanTerms": LOAN_TERMS,
        "roleLevels": ROLE_LEVELS,
        "roleEmoji": ROLE_EMOJI,
        "roleNames": ROLE_NAMES,
        "banLevels": BAN_LEVELS,
        "banNames": BAN_NAMES,
        "ticketCategories": TICKET_CATEGORIES,
        "mergeRules": MERGE_RULES,
    }
