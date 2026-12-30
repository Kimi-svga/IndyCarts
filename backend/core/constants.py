"""Константы игры."""

RARITY_BASIC = "basic"
RARITY_RARE = "rare"
RARITY_EPIC = "epic"
RARITY_MYTHIC = "mythic"
RARITY_LEGENDARY = "legendary"
RARITY_LIMITED = "limited"
RARITY_SEASON = "season"

RARITIES = [
    RARITY_BASIC, RARITY_RARE, RARITY_EPIC, RARITY_MYTHIC,
    RARITY_LEGENDARY, RARITY_LIMITED, RARITY_SEASON,
]

RARITY_NAMES = {
    RARITY_BASIC: "Basic",
    RARITY_RARE: "Rare",
    RARITY_EPIC: "Epic",
    RARITY_MYTHIC: "Mythic",
    RARITY_LEGENDARY: "Legendary",
    RARITY_LIMITED: "Limited",
    RARITY_SEASON: "Season",
}

RARITY_EMOJI = {
    RARITY_BASIC: "🔵",
    RARITY_RARE: "🟢",
    RARITY_EPIC: "🟣",
    RARITY_MYTHIC: "🟠",
    RARITY_LEGENDARY: "🟡",
    RARITY_LIMITED: "🔴",
    RARITY_SEASON: "⭐",
}

BASE_PRICES = {
    RARITY_BASIC: 100,
    RARITY_RARE: 300,
    RARITY_EPIC: 1000,
    RARITY_MYTHIC: 5000,
    RARITY_LEGENDARY: 20000,
    RARITY_LIMITED: 50000,
    RARITY_SEASON: 100000,
}

DROP_CHANCES = {
    RARITY_BASIC: 50,
    RARITY_RARE: 25,
    RARITY_EPIC: 15,
    RARITY_MYTHIC: 7,
    RARITY_LEGENDARY: 2.5,
    RARITY_LIMITED: 0.5,
    RARITY_SEASON: 0,
}

IW_CHANCE = 5
IW_MULTIPLIER = 3
FLOOR_MULTIPLIER = 0.3
CEILING_MULTIPLIER = 5.0
MARKET_FEE = 0.10
PVP_FEE = 10

MERGE_RULES = {
    RARITY_BASIC: {"result": RARITY_RARE, "chance": 0.7},
    RARITY_RARE: {"result": RARITY_EPIC, "chance": 0.7},
    RARITY_EPIC: {"result": RARITY_MYTHIC, "chance": 0.7},
    RARITY_MYTHIC: {"result": RARITY_LEGENDARY, "chance": 0.7},
    RARITY_LEGENDARY: {"result": RARITY_LIMITED, "chance": 0.2},
}

RESERVED_USERNAMES = {
    "owner", "admin", "support", "mod", "staff", "system", "bot",
    "p49", "indycarts", "bank", "market", "auction", "help", "official",
}

USERNAME_PATTERN = r"^[A-Za-z][A-Za-z0-9_]{2,19}$"


# ─────────────────────────────────────────────
# UI · Главное меню
# ─────────────────────────────────────────────

MAIN_MENU_TITLE = "❄️🎄 <b>Indy Carts</b> 🎄❄️"
MAIN_MENU_NEW_YEAR_GREETING = "🎄 <b>С Новым годом!</b> ❄️"

MAIN_MENU_BUTTONS = [
    ("👤 Профиль",   "profile"),
    ("🃏 Карты",     "cards"),
    ("💹 Биржа",     "market"),
    ("🎯 Аукцион",   "auction"),
    ("🛒 Магазин",   "shop"),
    ("⚔️ PvP",       "pvp"),
    ("🏦 Банк",      "bank"),
    ("🏰 Кланы",     "clans"),
    ("🏆 Рейтинг",   "rating"),
    ("👥 Рефералка", "ref"),
    ("🎁 Ежедневка", "daily"),
    ("💎 Indy+",     "plus"),
    ("🔄 Обмены", "trades"),
]


# ─────────────────────────────────────────────
# Банк
# ─────────────────────────────────────────────

LOAN_RATES = [
    (50_000,       0.15),
    (200_000,      0.20),
    (500_000,      0.25),
    (float("inf"), 0.30),
]

LOAN_TERMS = [
    (50_000,       7),
    (200_000,      14),
    (500_000,      30),
    (float("inf"), 45),
]

TRUST_RANKS = [
    (-999,         "⛔ Чёрный список"),
    (0,            "🥉 Новичок"),
    (20,           "🥈 Надёжный"),
    (50,           "🥇 Отличный"),
    (100,          "💎 Премиум"),
    (200,          "👑 Элита банка"),
]

TRUST_DELTA = {
    "early_repay":   +10,
    "on_time":       +5,
    "big_repay":     +15,
    "overdue":       -15,
    "refinance":     -3,
    "default":       -50,
}


# ─────────────────────────────────────────────
# PvP
# ─────────────────────────────────────────────

PVP_TITLES = [
    (2000, "👑 Легенда"),
    (1800, "🏆 Чемпион"),
    (1600, "⭐ Элита"),
    (1400, "🔥 Про"),
    (1200, "🟢 Новичок"),
    (0,    "⚪ Стажёр"),
]

PVP_SEASON_REWARDS = {
    1:  {"money": 100_000, "attempts": 50, "card": True,  "title": "👑 Чемпион"},
    2:  {"money": 75_000,  "attempts": 30, "card": False, "title": "🥈 Вице-чемпион"},
    3:  {"money": 50_000,  "attempts": 20, "card": False, "title": "🥉 Бронза"},
    4:  {"money": 30_000,  "attempts": 10, "card": False, "title": None},
    5:  {"money": 30_000,  "attempts": 10, "card": False, "title": None},
    6:  {"money": 15_000,  "attempts": 5,  "card": False, "title": None},
    7:  {"money": 15_000,  "attempts": 5,  "card": False, "title": None},
    8:  {"money": 15_000,  "attempts": 5,  "card": False, "title": None},
    9:  {"money": 15_000,  "attempts": 5,  "card": False, "title": None},
    10: {"money": 15_000,  "attempts": 5,  "card": False, "title": None},
}


# ─────────────────────────────────────────────
# Роли
# ─────────────────────────────────────────────

ROLE_LEVELS = {
    "owner": 100,
    "admin": 80,
    "moderator": 60,
    "helper": 40,
    "support": 30,
}

ROLE_EMOJI = {
    "owner": "👑",
    "admin": "🔴",
    "moderator": "🟡",
    "helper": "🟢",
    "support": "🔵",
}

ROLE_NAMES = {
    "owner": "Владелец",
    "admin": "Администратор",
    "moderator": "Модератор",
    "helper": "Помощник",
    "support": "Поддержка",
}


# ─────────────────────────────────────────────
# Ban Hammer
# ─────────────────────────────────────────────

BAN_LEVELS = {
    "warn": "⚠️",
    "mute": "🔇",
    "ban": "🚫",
}

BAN_NAMES = {
    "warn": "Предупреждение",
    "mute": "Мьют",
    "ban": "Бан",
}

MUTE_DURATIONS = [1, 24, 168]
BAN_DURATIONS = [168, 720, None]

BAN_BAD_WORDS = {
    "fuck", "shit", "bitch", "asshole",
    "бля", "хуй", "пизда", "ебать", "сука",
    "дурак", "идиот",
}

BAN_WARN_THRESHOLD = 3
BAN_SPAM_THRESHOLD = 10
BAN_WINTRADING_PAIRS = 5


# ─────────────────────────────────────────────
# Support System
# ─────────────────────────────────────────────

TICKET_CATEGORIES = {
    "bug":       "🐛 Баг / ошибка",
    "balance":   "💰 Проблема с балансом",
    "cards":     "🃏 Проблема с картами",
    "pvp":       "⚔️ Проблема с PvP",
    "bank":      "🏦 Проблема с банком",
    "plus":      "💎 Проблема с Indy+",
    "report":    "🚨 Жалоба на игрока",
    "apply":     "📋 Заявка в команду",
    "other":     "❓ Другое",
}

TICKET_PRIORITIES = {
    "low":    "🟢 Низкий",
    "normal": "🟡 Обычный",
    "high":   "🟠 Высокий",
    "urgent": "🔴 Срочный",
}

TICKET_STATUSES = {
    "open":     "📬 Открыт",
    "pending":  "⏳ В ожидании",
    "resolved": "✅ Решён",
    "closed":   "🔒 Закрыт",
}

TICKET_COOLDOWN_MINUTES = 15
TICKET_MAX_OPEN = 2
TICKET_AUTO_CLOSE_HOURS = 72


# ─────────────────────────────────────────────
# Trade
# ─────────────────────────────────────────────

TRADE_MAX_CARDS = 5
TRADE_MAX_MONEY = 1_000_000
TRADE_TIMEOUT_HOURS = 24

TRADE_STATUSES = {
    "pending": "⏳ ожидает",
    "accepted": "✅ принят",
    "declined": "❌ отклонён",
    "cancelled": "🚫 отменён",
    "expired": "⌛ истёк",
}


# ─────────────────────────────────────────────
# Auction
# ─────────────────────────────────────────────

AUCTION_DURATIONS = {
    "1h": ("1 час", 1),
    "6h": ("6 часов", 6),
    "24h": ("24 часа", 24),
    "3d": ("3 дня", 72),
}

AUCTION_MIN_BID_STEP = 0.05
AUCTION_COMMISSION = 10.0
AUCTION_COMMISSION_PLUS = 5.0

AUCTION_STATUSES = {
    "active": "🟢 активен",
    "sold": "✅ продан",
    "cancelled": "🚫 отменён",
    "expired": "⌛ истёк",
}


# ─────────────────────────────────────────────
# Clans (v1.5.0)
# ─────────────────────────────────────────────

CLAN_MIN_LEVEL = 1
CLAN_MAX_LEVEL = 10

CLAN_NAME_MIN = 3
CLAN_NAME_MAX = 24
CLAN_TAG_MIN = 2
CLAN_TAG_MAX = 4
CLAN_DESC_MAX = 200

# ОБНОВЛЕНИЕ: Цена снижена, первые 5 кланов бесплатно
CLAN_CREATE_PRICE = 0
CLAN_FREE_CREATION_LIMIT = 5
CLAN_TOP_LIMIT = 10

CLAN_ROLES = ["leader", "officer", "member"]
CLAN_BADGES = ("shield", "flame", "swords", "crosshair", "skull", "star", "crown", "zap")
DEFAULT_CLAN_BADGE = "shield"

CLAN_ROLE_LEVELS = {
    "leader": 100,
    "officer": 60,
    "member": 10,
}

CLAN_ROLE_EMOJI = {
    "leader": "👑",
    "officer": "⚔️",
    "member": "👤",
}

CLAN_ROLE_NAMES = {
    "leader": "Лидер",
    "officer": "Офицер",
    "member": "Участник",
}

CLAN_LEVELS = {
    1:  {"xp_required": 0,          "max_members": 10, "drop_bonus": 0.00, "money_bonus": 0.00, "auction_discount": 0.0, "extra_attempts": 0},
    2:  {"xp_required": 50_000,     "max_members": 15, "drop_bonus": 0.05, "money_bonus": 0.05, "auction_discount": 0.5, "extra_attempts": 0},
    3:  {"xp_required": 150_000,    "max_members": 20, "drop_bonus": 0.10, "money_bonus": 0.10, "auction_discount": 1.0, "extra_attempts": 0},
    4:  {"xp_required": 350_000,    "max_members": 25, "drop_bonus": 0.15, "money_bonus": 0.15, "auction_discount": 1.5, "extra_attempts": 1},
    5:  {"xp_required": 750_000,    "max_members": 30, "drop_bonus": 0.20, "money_bonus": 0.20, "auction_discount": 2.0, "extra_attempts": 1},
    6:  {"xp_required": 1_500_000,  "max_members": 35, "drop_bonus": 0.25, "money_bonus": 0.25, "auction_discount": 2.5, "extra_attempts": 2},
    7:  {"xp_required": 3_000_000,  "max_members": 40, "drop_bonus": 0.30, "money_bonus": 0.30, "auction_discount": 3.0, "extra_attempts": 2},
    8:  {"xp_required": 6_000_000,  "max_members": 45, "drop_bonus": 0.35, "money_bonus": 0.35, "auction_discount": 3.5, "extra_attempts": 3},
    9:  {"xp_required": 12_000_000, "max_members": 50, "drop_bonus": 0.40, "money_bonus": 0.40, "auction_discount": 4.0, "extra_attempts": 3},
    10: {"xp_required": 25_000_000, "max_members": 50, "drop_bonus": 0.50, "money_bonus": 0.50, "auction_discount": 5.0, "extra_attempts": 5},
}

CLAN_INVITE_TIMEOUT_HOURS = 48
CLAN_MAX_INVITES_PENDING = 20

CLAN_ACTIONS = {
    "create":    "🏰 Создание клана",
    "join":      "📥 Вступление",
    "leave":     "📤 Выход",
    "deposit":   "💰 Вклад в казну",
    "kick":      "🚪 Исключение",
    "promote":   "⬆️ Повышение",
    "demote":    "⬇️ Понижение",
    "level_up":  "🎉 Новый уровень",
    "disband":   "💥 Расформирование",
}
# ─────────────────────────────────────────────
# КЛАНЫ: КУБОК КОНСТРУКТОРОВ
# ─────────────────────────────────────────────

CLAN_DAILY_TASKS = {
    "drop":    {"limit": 10,    "score": 10, "name": "🎴 Сделать 10 дропов"},
    "pvp":     {"limit": 3,     "score": 15, "name": "⚔️ Выиграть 3 PvP"},
    "trade":   {"limit": 1,     "score": 20, "name": "🤝 Провести 1 обмен"},
    "deposit": {"limit": 10000, "score": 25, "name": "💰 Внести 10к в казну"},
}

CLAN_SPONSORS = {
    1: {"name": "Tecno",    "bonus": "drop",     "value": 0.02},
    2: {"name": "HSBC",     "bonus": "money",    "value": 0.03},
    3: {"name": "Bank to IndyCarts", "bonus": "auction",  "value": 1.0},
    4: {"name": "Мировой гран-при",   "bonus": "attempts", "value": 1},
    5: {"name": "Легенда трека",      "bonus": "all",      "value": 0.05},
}

CLAN_CUP_SEASON_DAYS = 30

CLAN_UPGRADES = {
    "garage": {
        "name": "Гараж",
        "description": "+2 участника за уровень",
        "max_level": 5,
        "base_cost": 5_000,
    },
    "aerodynamics": {
        "name": "Аэродинамика",
        "description": "+2% к дроп-бонусу за уровень",
        "max_level": 5,
        "base_cost": 7_500,
    },
    "engine": {
        "name": "Двигатель",
        "description": "+2% к монетному бонусу за уровень",
        "max_level": 5,
        "base_cost": 7_500,
    },
}

CLAN_BOOSTS = {
    "drop": {
        "name": "Удача дропа",
        "description": "+10% к дроп-бонусу",
        "cost": 10_000,
        "duration_days": 7,
        "value": 0.10,
    },
    "money": {
        "name": "Финансовый буст",
        "description": "+10% к монетному бонусу",
        "cost": 10_000,
        "duration_days": 7,
        "value": 0.10,
    },
    "attempts": {
        "name": "Дополнительные попытки",
        "description": "+1 попытка в ежедневную награду",
        "cost": 15_000,
        "duration_days": 7,
        "value": 1,
    },
    "auction": {
        "name": "Аукционный буст",
        "description": "+1% скидки на аукционе",
        "cost": 12_000,
        "duration_days": 7,
        "value": 1.0,
    },
}

BOLIDE_MAX_LEVEL = 10
PILOT_MAX_LEVEL = 10
BOLIDE_BASE_UPGRADE_COST = 2_500
PILOT_BASE_UPGRADE_COST = 3_000
BOLIDE_IDS = ("nova", "vector")


# ─────────────────────────────────────────────
# РЕФЕРАЛЬНАЯ СИСТЕМА
# ─────────────────────────────────────────────

# Базовые награды (за каждого друга)
REFERRAL_BONUS_MONEY = 1000       # Вместо 500
REFERRAL_BONUS_ATTEMPTS = 3       # Вместо 1

# Бонусы за количество (достижения)
REFERRAL_MILESTONES = {
    5: {"money": 5000, "attempts": 5},
    10: {"money": 15000, "attempts": 15},
    25: {"money": 50000, "attempts": 30},
    50: {"money": 150000, "attempts": 100},
    100: {"money": 500000, "attempts": 300},
} 
# ─── Зимний ивент 2.5 ───
WINTER_EVENT_START = 12
WINTER_EVENT_END = 31
WINTER_OPEN_WINDOW_HOURS = 48

ADVENT_REWARDS = {
    12: ("money", 1000, "lucide:coins", "1 000 монет"),
    13: ("attempts", 3, "lucide:ticket", "3 попытки"),
    14: ("snowflakes", 10, "lucide:snowflake", "10 снежинок"),
    15: ("money", 2500, "lucide:coins", "2 500 монет"),
    16: ("attempts", 5, "lucide:ticket", "5 попыток"),
    17: ("snowflakes", 15, "lucide:snowflake", "15 снежинок"),
    18: ("money", 5000, "lucide:coins", "5 000 монет"),
    19: ("snowflakes", 20, "lucide:snowflake", "20 снежинок"),
    20: ("attempts", 7, "lucide:ticket", "7 попыток"),
    21: ("card", "rare", "lucide:gift", "Случайная Rare-карта"),
    22: ("snowflakes", 25, "lucide:snowflake", "25 снежинок"),
    23: ("money", 10000, "lucide:coins", "10 000 монет"),
    24: ("snowflakes", 30, "lucide:snowflake", "30 снежинок"),
    25: ("card", "epic", "lucide:gift", "Случайная Epic-карта"),
    26: ("snowflakes", 40, "lucide:snowflake", "40 снежинок"),
    27: ("attempts", 10, "lucide:ticket", "10 попыток"),
    28: ("money", 25000, "lucide:coins", "25 000 монет"),
    29: ("snowflakes", 50, "lucide:snowflake", "50 снежинок"),
    30: ("card", "legendary", "lucide:gift", "Случайная Legendary-карта"),
    31: ("snowflakes", 100, "lucide:snowflake", "100 снежинок 🎉"),
}
