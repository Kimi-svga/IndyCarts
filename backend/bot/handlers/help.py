"""/help — список команд по роли игрока."""

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from backend.bot.utils.decorators import get_user_role
from backend.core.constants import ROLE_LEVELS

router = Router()


PLAYER_COMMANDS = """
<b>Игроку</b>

/start — регистрация и главное меню
/help — эта справка
/support — обратиться в поддержку
/promo — активировать промокод
/loan сумма — взять кредит
/repay сумма — погасить кредит
/duel @username — вызвать на PvP

<b>В группах</b>
/me — мой профиль
/top — топ-5 по PvP

<b>Кнопки меню</b>
Профиль, карты, биржа, аукцион, магазин, PvP, банк, кланы, рейтинг, рефералка, ежедневка, Indy+, обмены и кубик.
Рефинансирование — в разделе банка.
"""

SUPPORT_COMMANDS = """
🔵 <b>Поддержка</b>

/support_panel — панель обращений
"""

MODERATOR_COMMANDS = """
🟡 <b>Модератор</b>

/warn @user причина — предупреждение
/mute @user 24h причина — мьют
/banlist — активные наказания
/banhistory @user — история игрока
/userinfo @user — карточка игрока
/admins — команда проекта
/adminrole @user — информация о роли
"""

ADMIN_COMMANDS = """
🔴 <b>Администратор</b>

/admin — панель админа
/hire @user роль — назначить роль
/fire @user — снять роль
/alt — альт-аккаунты, только для ID из конфига
/ban @user 30d причина — бан
/unban @user — снять наказание
/addmoney @user сумма — добавить монеты
/setbalance @user сумма — установить баланс
/setgems @user количество — установить Indy Gems
/resetgems @user — обнулить Indy Gems
/checkgems @user — проверить Indy Gems
/givecard @user ID — выдать карту
/resetpvp @user — сбросить рейтинг
/importcards — импортировать JSON с картами
/event ID множитель — событие биржи
/setreward позиция тип значение — награды топа
/setpvpreward позиция деньги попытки [ID карты] — PvP-награды
/settitle @user текст — кастомный титул
/announce текст — пост в канал
/broadcast_plus — рассылка Indy+
/broadcast_top — рассылка топ-10
/stats — общая статистика
/stats_economy — экономика
/stats_cards — карты
/stats_pvp — PvP
/stats_plus — Indy+
/stats_tech — техника
/health — диагностика БД, Telegram API и webhook
/winter_add — добавить товар в зимний магазин
/winter_list — товары зимнего магазина
/winter_remove ID — удалить товар
/winter_toggle ID — скрыть или показать товар

<i>Назначение роли admin — только владельцу. /alt — только для ID из конфига.</i>
"""

OWNER_COMMANDS = """
👑 <b>Владелец</b>

/giveaway @user сумма — подарок монет
/create_badge код "Название" "Иконка" "Описание" — создать бейдж
/give_badge @user код — выдать бейдж
"""

ROLE_SECTIONS = (
    ("support", SUPPORT_COMMANDS),
    ("moderator", MODERATOR_COMMANDS),
    ("admin", ADMIN_COMMANDS),
    ("owner", OWNER_COMMANDS),
)


async def _build_help(telegram_id: int) -> str:
    role = await get_user_role(telegram_id)
    parts = ["📖 <b>Справка Indy Carts</b>\n", PLAYER_COMMANDS]

    if role is None:
        parts.append("\n<i>Ты ещё не зарегистрирован. /start</i>")
        return "".join(parts)

    level = ROLE_LEVELS.get(role, 0)
    for required_role, section in ROLE_SECTIONS:
        if level >= ROLE_LEVELS[required_role]:
            parts.append(section)

    parts.append("\n<i>Служебные команды видны только обладателям соответствующей роли.</i>")
    return "".join(parts)


def _split_help(text: str, limit: int = 3500) -> list[str]:
    chunks: list[str] = []
    current = ""

    for line in text.splitlines():
        candidate = f"{current}\n{line}" if current else line
        if current and len(candidate) > limit:
            chunks.append(current)
            current = line
        else:
            current = candidate

    if current:
        chunks.append(current)
    return chunks


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    for chunk in _split_help(await _build_help(message.from_user.id)):
        await message.answer(chunk, parse_mode="HTML")
