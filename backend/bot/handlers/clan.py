"""Кланы: Кубок, Норма, Спонсоры, Управление, Вклады (исправленный)."""

from html import escape

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder
from sqlalchemy import select

from backend.bot.keyboards.clan import (
    ClanMenu, get_clan_menu, get_create_cancel, get_create_confirm,
    get_cup_menu, get_no_clan_menu, get_manage_menu, get_search_cancel,
    get_leave_confirm, get_disband_confirm, get_kick_confirm, get_invites_menu
)
from backend.bot.keyboards.main import MainMenu
from backend.bot.utils.stable import safe_answer, safe_render
from backend.core.constants import (
    CLAN_BADGES, CLAN_BOOSTS, CLAN_MAX_LEVEL, CLAN_ROLE_EMOJI,
    CLAN_ROLE_NAMES, CLAN_SPONSORS, CLAN_UPGRADES,
)
from backend.core.logger import setup_logger
from backend.db.models import Clan, User
from backend.db.session import AsyncSessionLocal
from backend.services.clan import (
    accept_invite, award_clan_score, create_clan, create_invite, decline_invite,
    deposit, get_clan_member_count, get_clan_members, get_pending_invites,
    get_user_clan, has_pending_invites, join_clan, kick_member, leave_clan, search_clans,
)
from backend.services.clan_update import (
    buy_clan_boost, claim_daily_norm, get_cup_info, get_daily_norm,
    get_racing_profile, update_clan_settings, upgrade_clan, upgrade_racing_part,
)

router = Router()
logger = setup_logger()

class ClanState(StatesGroup):
    waiting_name = State()
    waiting_tag = State()
    waiting_deposit = State()
    waiting_invite = State()
    waiting_search = State()
    waiting_settings_name = State()
    waiting_settings_tag = State()
    waiting_settings_description = State()


# ═════════════════════════════════════════════
# ГЛАВНЫЙ ЭКРАН
# ═════════════════════════════════════════════

@router.callback_query(MainMenu.filter(F.action == "clans"))
async def cb_clans(query: CallbackQuery, state: FSMContext) -> None:
    await safe_answer(query)
    await state.clear()

    async with AsyncSessionLocal() as session:
        user = (await session.execute(select(User).where(User.telegram_id == query.from_user.id))).scalar_one_or_none()
        if not user: return

        clan, member = await get_user_clan(session, user.id)

        if not clan:
            pending = await get_pending_invites(session, user.id)
            invites_line = f"\n\n📨 <b>Приглашений: {len(pending)}</b>" if pending else ""

            text = (
                "🏎 <b>Кубок Конструкторов</b>\n\n"
                "Создай свою гоночную команду!\n"
                "Качай суточную норму, получай очки, привлекай спонсоров.\n\n"
                f"💰 Создание: <b>Бесплатно</b>{invites_line}"
            )
            await safe_render(
                query,
                text,
                get_no_clan_menu(has_incoming_invites=bool(pending)),
            )
            return

        count = await get_clan_member_count(session, clan.id)
        sp = CLAN_SPONSORS.get(min(clan.level, 5), CLAN_SPONSORS[1])
        
        text = (
            f"🏎 <b>[{clan.tag}] {clan.name}</b>\n"
            f"📝 <i>{clan.description or 'Без описания'}</i>\n\n"
            f"⭐ Уровень: <b>{clan.level}</b>/{CLAN_MAX_LEVEL}\n"
            f"📈 XP: <b>{clan.xp:,}</b>\n"
            f"🏆 Очки сезона: <b>{clan.weekly_score}</b>\n"
            f"💰 Казна: <b>{clan.treasury:,}</b>\n"
            f"👥 Состав: <b>{count}</b>\n"
            f"🔧 Улучшения: гараж {clan.garage_level or 0}, aero {clan.aerodynamics_level or 0}, мотор {clan.engine_level or 0}\n"
            f"🤝 Спонсор: <b>{clan.sponsor_name}</b>\n\n"
            f"👤 Твоя роль: {CLAN_ROLE_EMOJI.get(member.role, '👤')} {CLAN_ROLE_NAMES.get(member.role, member.role)}"
        )
        has_incoming_invites = await has_pending_invites(session, user.id)
        if has_incoming_invites:
            text += "\n\n📨 <b>Есть приглашения</b> — открой уведомления"
        await safe_render(
            query,
            text,
            get_clan_menu(member.role, has_incoming_invites=has_incoming_invites),
        )


@router.callback_query(ClanMenu.filter(F.action == "menu"))
async def cb_menu(query: CallbackQuery, state: FSMContext) -> None:
    await safe_answer(query)
    await cb_clans(query, state)


@router.callback_query(ClanMenu.filter(F.action == "invites"))
async def cb_invites(query: CallbackQuery, state: FSMContext) -> None:
    await safe_answer(query)
    async with AsyncSessionLocal() as session:
        user = (await session.execute(select(User).where(User.telegram_id == query.from_user.id))).scalar_one_or_none()
        if user is None:
            await safe_render(query, "❌ Сначала /start", get_no_clan_menu())
            return
        pending = await get_pending_invites(session, user.id)

    if not pending:
        await cb_clans(query, state)
        return

    text = "📨 <b>Приглашения в кланы:</b>"
    for invite, invited_clan, inviter in pending:
        text += (
            f"\n\n🏰 [{escape(invited_clan.tag)}] {escape(invited_clan.name)}\n"
            f"От: @{escape(inviter.username)}\n"
            f"⏳ Действует до: {invite.expires_at:%d.%m.%Y %H:%M}"
        )

    await safe_render(
        query,
        text,
        get_invites_menu([invite.id for invite, _, _ in pending]),
    )


@router.callback_query(ClanMenu.filter(F.action == "accept_invite"))
async def cb_accept_invite(query: CallbackQuery, callback_data: ClanMenu) -> None:
    async with AsyncSessionLocal() as session:
        user = (await session.execute(select(User).where(User.telegram_id == query.from_user.id))).scalar_one_or_none()
        if user is None:
            await safe_answer(query, "❌ Сначала /start", show_alert=True)
            return

        result = await accept_invite(session, user, callback_data.invite_id)
        if not result.ok:
            await safe_answer(query, f"❌ {result.reason}", show_alert=True)
            return
        clan = await session.get(Clan, result.clan_id)

    await safe_answer(query, "✅ Приглашение принято")
    clan_text = f"[{escape(clan.tag)}] {escape(clan.name)}" if clan else f"#{result.clan_id}"
    await safe_render(
        query,
        f"🎉 <b>Ты в клане {clan_text}!</b>\n\nОткрывай Кубок и суточную норму.",
        get_clan_menu("member"),
    )


@router.callback_query(ClanMenu.filter(F.action == "decline_invite"))
async def cb_decline_invite(
    query: CallbackQuery,
    callback_data: ClanMenu,
    state: FSMContext,
) -> None:
    async with AsyncSessionLocal() as session:
        user = (await session.execute(select(User).where(User.telegram_id == query.from_user.id))).scalar_one_or_none()
        if user is None:
            await safe_answer(query, "❌ Сначала /start", show_alert=True)
            return

        result = await decline_invite(session, user, callback_data.invite_id)
        if not result.ok:
            await safe_answer(query, f"❌ {result.reason}", show_alert=True)
            return

    await safe_answer(query, "✅ Приглашение отклонено")
    await cb_invites(query, state)


# ═════════════════════════════════════════════
# СОЗДАНИЕ И ПОИСК
# ═════════════════════════════════════════════

@router.callback_query(ClanMenu.filter(F.action == "create_start"))
async def cb_create_start(query: CallbackQuery, state: FSMContext) -> None:
    await safe_answer(query)
    await state.set_state(ClanState.waiting_name)
    await safe_render(query, "🏎 <b>Шаг 1/2: Название команды</b>\n\n(3–24 символа):", get_create_cancel())

@router.message(ClanState.waiting_name, F.text)
async def handle_name(message: Message, state: FSMContext) -> None:
    name = message.text.strip()
    if not (3 <= len(name) <= 24):
        return await message.answer("❌ От 3 до 24 символов")
    await state.update_data(name=name)
    await state.set_state(ClanState.waiting_tag)
    await message.answer(f"✅ {name}\n\n<b>Шаг 2/2: Тег команды</b>\n(2–4 буквы A-Z):", parse_mode="HTML")

@router.message(ClanState.waiting_tag, F.text)
async def handle_tag(message: Message, state: FSMContext) -> None:
    tag = message.text.strip().upper()
    if not (2 <= len(tag) <= 4) or not tag.isalpha():
        return await message.answer("❌ Только 2–4 буквы A-Z")
    await state.update_data(tag=tag)
    data = await state.get_data()
    text = f"🏎 <b>Проверь данные</b>\n\nНазвание: {data['name']}\nТег: [{tag}]\n\nСоздать команду? (Бесплатно)"
    await message.answer(text, reply_markup=get_create_confirm(), parse_mode="HTML")

@router.callback_query(ClanMenu.filter(F.action == "create_confirm"))
async def cb_create_confirm(query: CallbackQuery, state: FSMContext) -> None:
    await safe_answer(query)
    data = await state.get_data()
    await state.clear()

    async with AsyncSessionLocal() as session:
        user = (await session.execute(select(User).where(User.telegram_id == query.from_user.id))).scalar_one_or_none()
        result = await create_clan(
            session, user, data["name"], data["tag"],
        )
        if not result.ok:
            return await safe_render(query, f"❌ {result.reason}", get_no_clan_menu())

    await safe_render(query, "🎉 <b>Команда создана!</b>", get_clan_menu("leader"))


@router.callback_query(ClanMenu.filter(F.action == "search"))
async def cb_search(query: CallbackQuery, state: FSMContext) -> None:
    await safe_answer(query)
    await state.set_state(ClanState.waiting_search)
    await safe_render(query, "🔍 <b>Введи название или тег клана:</b>", get_search_cancel())

@router.message(ClanState.waiting_search, F.text)
async def handle_search(message: Message, state: FSMContext) -> None:
    q = message.text.strip()
    await state.clear()
    async with AsyncSessionLocal() as session:
        results = await search_clans(session, q)

    if not results:
        return await message.answer(f"❌ Ничего не найдено по «{q}»")

    b = InlineKeyboardBuilder()
    for clan in results: # search_clans возвращает список Clan, а не (Clan, count)
        b.button(text=f"[{clan.tag}] {clan.name}", callback_data=ClanMenu(action="view_clan", clan_id=clan.id).pack())
    b.button(text="🔙 Назад", callback_data=ClanMenu(action="menu").pack())
    b.adjust(1)
    await message.answer("🔍 <b>Результаты поиска:</b>", reply_markup=b.as_markup(), parse_mode="HTML")


# ═════════════════════════════════════════════
# НОРМА И КУБОК
# ═════════════════════════════════════════════

@router.callback_query(ClanMenu.filter(F.action == "daily"))
async def cb_daily(query: CallbackQuery) -> None:
    await safe_answer(query)
    async with AsyncSessionLocal() as session:
        user = (await session.execute(select(User).where(User.telegram_id == query.from_user.id))).scalar_one_or_none()
        data = await get_daily_norm(session, user.id)
        if data is None:
            return await safe_render(query, "❌ Ты не в клане", get_no_clan_menu())

    text = "📋 <b>Суточная норма</b>\n\n"
    for task in data["tasks"]:
        mark = "✅" if task["completed"] else "⏳"
        text += (
            f"{mark} {task['name']}: {task['progress']}/{task['limit']} "
            f"(+{task['points']} очков)\n"
        )
    text += (
        f"\n🔥 Заработано сегодня: <b>{data['daily_score']}</b> очков\n"
        f"🏆 Сезонный кубок: {data['claimed_points'] if data['claimed'] else 0} очков получено"
    )
    b = InlineKeyboardBuilder()
    if data["can_claim"]:
        b.button(text="🎁 Получить норму", callback_data=ClanMenu(action="daily_claim").pack())
    b.button(text="🔙 Назад", callback_data=ClanMenu(action="menu").pack())
    b.adjust(1)
    await safe_render(query, text, b.as_markup())


@router.callback_query(ClanMenu.filter(F.action == "daily_claim"))
async def cb_daily_claim(query: CallbackQuery) -> None:
    await safe_answer(query)
    async with AsyncSessionLocal() as session:
        user = (await session.execute(select(User).where(User.telegram_id == query.from_user.id))).scalar_one_or_none()
        result = await claim_daily_norm(session, user.id)
        if not result.ok:
            return await safe_answer(query, f"❌ {result.reason}", show_alert=True)
    await safe_render(
        query,
        f"✅ Суточная норма получена: <b>+{result.data['points']}</b> очков в кубок",
        get_clan_menu("member"),
    )


@router.callback_query(ClanMenu.filter(F.action == "cup"))
async def cb_cup(query: CallbackQuery) -> None:
    await safe_answer(query)
    async with AsyncSessionLocal() as session:
        info = await get_cup_info(session)
    season = info["season"]
    text = (
        f"🏆 <b>Кубок Конструкторов S{season['number']}</b>\n\n"
        f"Сезон: 30 дней · осталось <b>{season['days_left']}</b> дней\n"
        "Ежедневная норма переносится в общий сезонный счёт.\n"
        "Топ-10 получает награды при завершении сезона."
    )
    await safe_render(query, text, get_cup_menu())


@router.callback_query(ClanMenu.filter(F.action == "cup_top"))
async def cb_cup_top(query: CallbackQuery) -> None:
    await safe_answer(query)
    async with AsyncSessionLocal() as session:
        info = await get_cup_info(session)
    text = f"🏆 <b>Топ-10 · сезон S{info['season']['number']}</b>\n\n"
    medals = ["🥇", "🥈", "🥉"]
    if not info["top"]:
        text += "Пока нет активных кланов."
    for clan in info["top"]:
        index = clan["position"]
        medal = medals[index - 1] if index <= 3 else f"{index}."
        text += f"{medal} <b>[{clan['tag']}]</b> {clan['name']} — {clan['score']} оч.\n"
    b = InlineKeyboardBuilder()
    b.button(text="🔙 Назад", callback_data=ClanMenu(action="cup").pack())
    await safe_render(query, text, b.as_markup())

@router.callback_query(ClanMenu.filter(F.action == "sponsor"))
async def cb_sponsor(query: CallbackQuery) -> None:
    await safe_answer(query)
    async with AsyncSessionLocal() as session:
        user = (await session.execute(select(User).where(User.telegram_id == query.from_user.id))).scalar_one_or_none()
        clan, _ = await get_user_clan(session, user.id)
        if clan is None:
            return await safe_render(query, "❌ Ты не в клане", get_no_clan_menu())
    
    text = f"🤝 <b>Спонсоры команды</b>\n\nТекущий: <b>{clan.sponsor_name}</b>\n\n"
    for lvl, data in CLAN_SPONSORS.items():
        status = "✅" if clan.level >= lvl else "🔒"
        text += f"{status} {lvl} ур. — {data['name']} (+{data['value']} к {data['bonus']})\n"
    b = InlineKeyboardBuilder()
    b.button(text="🔙 Назад", callback_data=ClanMenu(action="cup").pack())
    await safe_render(query, text, b.as_markup())


# ═════════════════════════════════════════════
# ВКЛАД И ПОЗИЦИЯ
# ═════════════════════════════════════════════

@router.callback_query(ClanMenu.filter(F.action == "deposit"))
async def cb_deposit(query: CallbackQuery, state: FSMContext) -> None:
    await safe_answer(query)
    await state.set_state(ClanState.waiting_deposit)
    await safe_render(query, "💰 <b>Введи сумму вклада в казну:</b>", get_create_cancel())

@router.message(ClanState.waiting_deposit, F.text)
async def handle_deposit(message: Message, state: FSMContext) -> None:
    try:
        amount = int(message.text.strip())
        if amount <= 0: raise ValueError
    except ValueError:
        return await message.answer("❌ Введи положительное число")

    await state.clear()
    async with AsyncSessionLocal() as session:
        user = (await session.execute(select(User).where(User.telegram_id == message.from_user.id))).scalar_one_or_none()
        
        result = await deposit(session, user, amount)
        if not result.ok:
            return await message.answer(f"❌ {result.reason}")
        pts = await award_clan_score(session, user.id, "deposit", amount)
        rewards = result.data.get("level_up_rewards", [])
        reward_text = ""
        if rewards:
            reward_text = "\n🎉 Награды за уровень: " + ", ".join(
                f"+{item['money']:,} монет, +{item['attempts']} попыток"
                for item in rewards
            )

    await message.answer(
        f"✅ Внесено {amount:,} монет!\n"
        f"📋 Прогресс суточной нормы: +{pts} очков.\n"
        "Забери норму в разделе «Суточная норма»." + reward_text,
        parse_mode="HTML",
    )


@router.callback_query(ClanMenu.filter(F.action == "leaderboard"))
async def cb_leaderboard(query: CallbackQuery) -> None:
    await safe_answer(query)
    async with AsyncSessionLocal() as session:
        user = (await session.execute(select(User).where(User.telegram_id == query.from_user.id))).scalar_one_or_none()
        clan, me = await get_user_clan(session, user.id)
        if not clan: return await safe_render(query, "❌ Ты не в клане", get_no_clan_menu())
        members = await get_clan_members(session, clan.id)

    members.sort(key=lambda x: x[0].contribution, reverse=True)
    text = f"📊 <b>Позиция в [{clan.tag}]</b>\n\n"
    medals = ["🥇", "🥈", "🥉"]
    my_rank, diff = 0, 0
    for i, (m, u) in enumerate(members):
        rank = i + 1
        if u.id == user.id: my_rank = rank
        if rank == my_rank - 1: diff = m.contribution - me.contribution
        mark = " 👈 <b>(Ты)</b>" if u.id == user.id else ""
        prefix = medals[i] if i < 3 else f"{rank}."
        text += f"{prefix} @{u.username} — {m.contribution:,}{mark}\n"

    text += "\n━━━━━━━━━━━━━━━━━━\n"
    if my_rank == 1: text += "👑 <b>Ты лидер команды!</b>"
    elif my_rank > 1: text += f"🎯 До {my_rank - 1} места: <b>{diff:,}</b> монет."

    b = InlineKeyboardBuilder()
    b.button(text="🔙 Назад", callback_data=ClanMenu(action="menu").pack())
    await safe_render(query, text, b.as_markup())


# ═════════════════════════════════════════════
# УПРАВЛЕНИЕ, КИК, ВЫХОД
# ═════════════════════════════════════════════

@router.callback_query(ClanMenu.filter(F.action == "members_view"))
async def cb_members_view(query: CallbackQuery) -> None:
    await safe_answer(query)
    async with AsyncSessionLocal() as session:
        user = (await session.execute(select(User).where(User.telegram_id == query.from_user.id))).scalar_one_or_none()
        clan, _ = await get_user_clan(session, user.id)
        if clan is None:
            return await safe_render(query, "❌ Ты не в клане", get_no_clan_menu())
        members = await get_clan_members(session, clan.id)

    text = f"👥 <b>Состав [{clan.tag}]</b>\n\n"
    for m, u in members:
        emoji = CLAN_ROLE_EMOJI.get(m.role, "👤")
        text += f"{emoji} <b>@{u.username}</b> — вклад: {m.contribution:,}\n"
    b = InlineKeyboardBuilder()
    b.button(text="🔙 Назад", callback_data=ClanMenu(action="menu").pack())
    await safe_render(query, text, b.as_markup())


@router.callback_query(ClanMenu.filter(F.action == "manage"))
async def cb_manage(query: CallbackQuery) -> None:
    await safe_answer(query)
    async with AsyncSessionLocal() as session:
        user = (await session.execute(select(User).where(User.telegram_id == query.from_user.id))).scalar_one_or_none()
        clan, member = await get_user_clan(session, user.id)
    if not clan or member is None or member.role not in ("leader", "officer"):
        return await safe_answer(query, "⛔ Нет доступа", show_alert=True)
    await safe_render(query, f"⚙️ <b>Управление [{clan.tag}]</b>", get_manage_menu(member.role))

@router.callback_query(ClanMenu.filter(F.action == "invite"))
async def cb_invite(query: CallbackQuery, state: FSMContext) -> None:
    await safe_answer(query)
    await state.set_state(ClanState.waiting_invite)
    await safe_render(query, "📨 <b>Введи @username игрока для приглашения:</b>", get_create_cancel())

@router.message(ClanState.waiting_invite, F.text)
async def handle_invite(message: Message, state: FSMContext) -> None:
    target_name = message.text.strip().lstrip("@").lower()
    await state.clear()
    
    async with AsyncSessionLocal() as session:
        user = (await session.execute(select(User).where(User.telegram_id == message.from_user.id))).scalar_one_or_none()
        clan, member = await get_user_clan(session, user.id)
        if clan is None or member is None or member.role not in ("leader", "officer"):
            return await message.answer("❌ Нет прав")

        target = (await session.execute(select(User).where(User.username_normalized == target_name))).scalar_one_or_none()
        if not target: 
            return await message.answer(f"❌ @{target_name} не найден")
        
        # ИСПРАВЛЕНО: create_invite принимает (session, actor, target_user_id)
        result = await create_invite(session, user, target.id)
        if not result.ok:
            return await message.answer(f"❌ {result.reason}")
        
        target_tg = target.telegram_id
        
    await message.answer(f"✅ Приглашение отправлено @{target_name}")
    invitation_text = (
        "📨 <b>Тебя пригласили в клан</b>\n\n"
        f"🏰 [{escape(clan.tag)}] {escape(clan.name)}\n"
        f"От: @{escape(message.from_user.username or 'игрок')}\n\n"
        "Прими или отклони приглашение кнопками ниже 👇"
    )
    try:
        await message.bot.send_message(
            target_tg,
            invitation_text,
            reply_markup=get_invites_menu([result.data["invite_id"]]),
            parse_mode="HTML",
        )
    except Exception:
        pass

@router.callback_query(ClanMenu.filter(F.action == "leave"))
async def cb_leave(query: CallbackQuery) -> None:
    await safe_answer(query)
    await safe_render(query, "⚠️ <b>Покинуть клан?</b>\n\nТвой вклад сгорит.", get_leave_confirm())

@router.callback_query(ClanMenu.filter(F.action == "leave_confirm"))
async def cb_leave_confirm(query: CallbackQuery) -> None:
    await safe_answer(query)
    async with AsyncSessionLocal() as session:
        user = (await session.execute(select(User).where(User.telegram_id == query.from_user.id))).scalar_one_or_none()
        
        # ИСПРАВЛЕНО: leave_clan возвращает ClanResult
        result = await leave_clan(session, user)
        if not result.ok:
            return await safe_answer(query, f"❌ {result.reason}", show_alert=True)
            
    await safe_render(query, "🚪 <b>Ты покинул клан</b>", get_no_clan_menu())

@router.callback_query(ClanMenu.filter(F.action == "disband"))
async def cb_disband(query: CallbackQuery) -> None:
    await safe_answer(query)
    await safe_render(query, "💥 <b>Распустить клан?</b>", get_disband_confirm())

@router.callback_query(ClanMenu.filter(F.action == "disband_confirm"))
async def cb_disband_confirm(query: CallbackQuery) -> None:
    await safe_answer(query)
    async with AsyncSessionLocal() as session:
        user = (await session.execute(select(User).where(User.telegram_id == query.from_user.id))).scalar_one_or_none()
        clan, member = await get_user_clan(session, user.id)
        if not clan or member is None or member.role != "leader":
            return await safe_answer(query, "⛔ Только лидер", show_alert=True)
        clan.is_active = False
        await session.commit()
    await safe_render(query, "💀 <b>Клан распущен</b>", get_no_clan_menu())

@router.callback_query(ClanMenu.filter(F.action == "kick"))
async def cb_kick(query: CallbackQuery, callback_data: ClanMenu) -> None:
    await safe_answer(query)
    await safe_render(query, "⚠️ <b>Исключить участника?</b>", get_kick_confirm(callback_data.user_id))

@router.callback_query(ClanMenu.filter(F.action == "kick_confirm"))
async def cb_kick_confirm(query: CallbackQuery, callback_data: ClanMenu) -> None:
    await safe_answer(query)
    async with AsyncSessionLocal() as session:
        user = (await session.execute(select(User).where(User.telegram_id == query.from_user.id))).scalar_one_or_none()
        clan, member = await get_user_clan(session, user.id)
        
        # ИСПРАВЛЕНО: kick_member принимает (session, actor, target_user_id)
        result = await kick_member(session, user, callback_data.user_id)
        if not result.ok:
            return await safe_answer(query, f"❌ {result.reason}", show_alert=True)
            
    await safe_render(query, "✅ Участник исключён", get_manage_menu(member.role))


@router.callback_query(ClanMenu.filter(F.action == "list"))
async def cb_clan_list(query: CallbackQuery) -> None:
    await safe_answer(query)
    async with AsyncSessionLocal() as session:
        clans = (await session.execute(
            select(Clan)
            .where(Clan.is_active == True)
            .order_by(Clan.weekly_score.desc(), Clan.xp.desc())
            .limit(20)
        )).scalars().all()
    b = InlineKeyboardBuilder()
    for clan in clans:
        b.button(
            text=f"[{clan.tag}] {clan.name} · {clan.weekly_score} оч.",
            callback_data=ClanMenu(action="view_clan", clan_id=clan.id).pack(),
        )
    b.button(text="🔙 Назад", callback_data=ClanMenu(action="menu").pack())
    b.adjust(1)
    text = "🏰 <b>Каталог кланов</b>" if clans else "🏰 Активных кланов пока нет."
    await safe_render(query, text, b.as_markup())


@router.callback_query(ClanMenu.filter(F.action == "view_clan"))
async def cb_view_clan(query: CallbackQuery, callback_data: ClanMenu) -> None:
    await safe_answer(query)
    async with AsyncSessionLocal() as session:
        user = (await session.execute(select(User).where(User.telegram_id == query.from_user.id))).scalar_one_or_none()
        clan = await session.get(Clan, callback_data.clan_id)
        if clan is None or not clan.is_active:
            return await safe_answer(query, "❌ Клан не найден", show_alert=True)
        members = await get_clan_members(session, clan.id)
        _, current_member = await get_user_clan(session, user.id)
    text = (
        f"🏰 <b>[{clan.tag}] {clan.name}</b>\n"
        f"📝 {clan.description or 'Без описания'}\n\n"
        f"⭐ Уровень {clan.level} · 🏆 {clan.weekly_score} очков сезона\n"
        f"👥 Участников: {len(members)} · {'🔓 Открыт' if clan.is_open else '🔒 По приглашениям'}\n\n"
    )
    for member, member_user in members:
        emoji = CLAN_ROLE_EMOJI.get(member.role, "👤")
        text += f"{emoji} @{member_user.username} — {member.contribution:,}\n"
    b = InlineKeyboardBuilder()
    if clan.is_open and current_member is None:
        b.button(text="➕ Вступить", callback_data=ClanMenu(action="join_clan", clan_id=clan.id).pack())
    b.button(text="🔙 Каталог", callback_data=ClanMenu(action="list").pack())
    b.adjust(1)
    await safe_render(query, text, b.as_markup())


@router.callback_query(ClanMenu.filter(F.action == "join_clan"))
async def cb_join_clan(query: CallbackQuery, callback_data: ClanMenu) -> None:
    await safe_answer(query)
    async with AsyncSessionLocal() as session:
        user = (await session.execute(select(User).where(User.telegram_id == query.from_user.id))).scalar_one_or_none()
        result = await join_clan(session, user, callback_data.clan_id)
        if not result.ok:
            return await safe_answer(query, f"❌ {result.reason}", show_alert=True)
    await safe_render(query, "✅ Ты вступил в клан", get_clan_menu("member"))


@router.callback_query(ClanMenu.filter(F.action == "settings"))
async def cb_settings(query: CallbackQuery) -> None:
    await safe_answer(query)
    async with AsyncSessionLocal() as session:
        user = (await session.execute(select(User).where(User.telegram_id == query.from_user.id))).scalar_one_or_none()
        clan, member = await get_user_clan(session, user.id)
        if clan is None or member is None or member.role != "leader":
            return await safe_answer(query, "⛔ Только лидер", show_alert=True)
        text = (
            f"⚙️ <b>Настройки [{clan.tag}]</b>\n\n"
            f"Название: {clan.name}\nТег: [{clan.tag}]\n"
            f"Описание: {clan.description or '—'}\n"
            f"Вступление: {'открыто' if clan.is_open else 'по приглашениям'}\n"
            f"Значок: {clan.badge}"
        )
    b = InlineKeyboardBuilder()
    b.button(text="✏️ Название", callback_data=ClanMenu(action="settings_name").pack())
    b.button(text="✏️ Тег", callback_data=ClanMenu(action="settings_tag").pack())
    b.button(text="📝 Описание", callback_data=ClanMenu(action="settings_description").pack())
    b.button(text="🔓/🔒 Вступление", callback_data=ClanMenu(action="settings_toggle").pack())
    b.button(text="🛡 Значок", callback_data=ClanMenu(action="settings_badge").pack())
    b.button(text="🔙 Управление", callback_data=ClanMenu(action="manage").pack())
    b.adjust(2, 2, 2, 1, 1)
    await safe_render(query, text, b.as_markup())


@router.callback_query(ClanMenu.filter(F.action == "settings_toggle"))
async def cb_settings_toggle(query: CallbackQuery) -> None:
    await safe_answer(query)
    async with AsyncSessionLocal() as session:
        user = (await session.execute(select(User).where(User.telegram_id == query.from_user.id))).scalar_one_or_none()
        clan, member = await get_user_clan(session, user.id)
        if clan is None or member is None or member.role != "leader":
            return await safe_answer(query, "⛔ Только лидер", show_alert=True)
        result = await update_clan_settings(session, user, is_open=not clan.is_open)
        if not result.ok:
            return await safe_answer(query, f"❌ {result.reason}", show_alert=True)
    await safe_render(query, "✅ Настройки сохранены", get_manage_menu("leader"))


@router.callback_query(ClanMenu.filter(F.action == "settings_badge"))
async def cb_settings_badge(query: CallbackQuery) -> None:
    await safe_answer(query)
    async with AsyncSessionLocal() as session:
        user = (await session.execute(select(User).where(User.telegram_id == query.from_user.id))).scalar_one_or_none()
        clan, member = await get_user_clan(session, user.id)
        if clan is None or member is None or member.role != "leader":
            return await safe_answer(query, "⛔ Только лидер", show_alert=True)
        next_badge = CLAN_BADGES[(CLAN_BADGES.index(clan.badge) + 1) % len(CLAN_BADGES)] if clan.badge in CLAN_BADGES else CLAN_BADGES[0]
        result = await update_clan_settings(session, user, badge=next_badge)
        if not result.ok:
            return await safe_answer(query, f"❌ {result.reason}", show_alert=True)
    await safe_render(query, f"✅ Значок изменён: {next_badge}", get_manage_menu("leader"))


@router.callback_query(ClanMenu.filter(F.action == "settings_name"))
async def cb_settings_name(query: CallbackQuery, state: FSMContext) -> None:
    await safe_answer(query)
    await state.set_state(ClanState.waiting_settings_name)
    await safe_render(query, "✏️ Введи новое название клана:", get_create_cancel())


@router.message(ClanState.waiting_settings_name, F.text)
async def handle_settings_name(message: Message, state: FSMContext) -> None:
    name = message.text.strip()
    await state.clear()
    async with AsyncSessionLocal() as session:
        user = (await session.execute(select(User).where(User.telegram_id == message.from_user.id))).scalar_one_or_none()
        result = await update_clan_settings(session, user, name=name)
        if not result.ok:
            return await message.answer(f"❌ {result.reason}")
    await message.answer("✅ Название обновлено")


@router.callback_query(ClanMenu.filter(F.action == "settings_tag"))
async def cb_settings_tag(query: CallbackQuery, state: FSMContext) -> None:
    await safe_answer(query)
    await state.set_state(ClanState.waiting_settings_tag)
    await safe_render(query, "✏️ Введи новый тег (2–4 буквы):", get_create_cancel())


@router.message(ClanState.waiting_settings_tag, F.text)
async def handle_settings_tag(message: Message, state: FSMContext) -> None:
    tag = message.text.strip().upper()
    await state.clear()
    async with AsyncSessionLocal() as session:
        user = (await session.execute(select(User).where(User.telegram_id == message.from_user.id))).scalar_one_or_none()
        result = await update_clan_settings(session, user, tag=tag)
        if not result.ok:
            return await message.answer(f"❌ {result.reason}")
    await message.answer("✅ Тег обновлён")


@router.callback_query(ClanMenu.filter(F.action == "settings_description"))
async def cb_settings_description(query: CallbackQuery, state: FSMContext) -> None:
    await safe_answer(query)
    await state.set_state(ClanState.waiting_settings_description)
    await safe_render(query, "📝 Введи описание клана (до 200 символов):", get_create_cancel())


@router.message(ClanState.waiting_settings_description, F.text)
async def handle_settings_description(message: Message, state: FSMContext) -> None:
    description = message.text.strip()
    await state.clear()
    async with AsyncSessionLocal() as session:
        user = (await session.execute(select(User).where(User.telegram_id == message.from_user.id))).scalar_one_or_none()
        result = await update_clan_settings(session, user, description=description)
        if not result.ok:
            return await message.answer(f"❌ {result.reason}")
    await message.answer("✅ Описание обновлено")


@router.callback_query(ClanMenu.filter(F.action == "upgrades"))
async def cb_upgrades(query: CallbackQuery) -> None:
    await safe_answer(query)
    async with AsyncSessionLocal() as session:
        user = (await session.execute(select(User).where(User.telegram_id == query.from_user.id))).scalar_one_or_none()
        clan, member = await get_user_clan(session, user.id)
        if clan is None or member is None or member.role != "leader":
            return await safe_answer(query, "⛔ Только лидер", show_alert=True)
        text = f"🔧 <b>Улучшения [{clan.tag}]</b>\n💰 Казна: {clan.treasury:,}\n\n"
        for key, config in CLAN_UPGRADES.items():
            current = getattr(clan, f"{key}_level", 0) or 0
            cost = config["base_cost"] * (current + 1)
            text += f"• {config['name']} {current}/{config['max_level']} — {config['description']}; следующий: {cost:,}\n"
    b = InlineKeyboardBuilder()
    for key, config in CLAN_UPGRADES.items():
        b.button(text=f"⬆ {config['name']}", callback_data=ClanMenu(action="upgrade_buy", value=key).pack())
    b.button(text="🔙 Управление", callback_data=ClanMenu(action="manage").pack())
    b.adjust(1)
    await safe_render(query, text, b.as_markup())


@router.callback_query(ClanMenu.filter(F.action == "upgrade_buy"))
async def cb_upgrade_buy(query: CallbackQuery, callback_data: ClanMenu) -> None:
    await safe_answer(query)
    async with AsyncSessionLocal() as session:
        user = (await session.execute(select(User).where(User.telegram_id == query.from_user.id))).scalar_one_or_none()
        result = await upgrade_clan(session, user, callback_data.value)
        if not result.ok:
            return await safe_answer(query, f"❌ {result.reason}", show_alert=True)
    await safe_render(query, "✅ Улучшение куплено", get_manage_menu("leader"))


@router.callback_query(ClanMenu.filter(F.action == "boosts"))
async def cb_boosts(query: CallbackQuery) -> None:
    await safe_answer(query)
    async with AsyncSessionLocal() as session:
        user = (await session.execute(select(User).where(User.telegram_id == query.from_user.id))).scalar_one_or_none()
        clan, member = await get_user_clan(session, user.id)
        if clan is None or member is None or member.role not in ("leader", "officer"):
            return await safe_answer(query, "⛔ Нет прав", show_alert=True)
        text = f"🚀 <b>Бусты клана</b>\n💰 Казна: {clan.treasury:,}\n\n"
        for key, config in CLAN_BOOSTS.items():
            text += f"• {config['name']} — {config['description']}; {config['cost']:,} монет, {config['duration_days']} дней\n"
        if clan.boost_type and clan.boost_ends_at:
            text += f"\nАктивный: {clan.boost_type} до {clan.boost_ends_at:%d.%m.%Y %H:%M}"
    b = InlineKeyboardBuilder()
    for key, config in CLAN_BOOSTS.items():
        b.button(text=f"🚀 {config['name']}", callback_data=ClanMenu(action="boost_buy", value=key).pack())
    b.button(text="🔙 Управление", callback_data=ClanMenu(action="manage").pack())
    b.adjust(1)
    await safe_render(query, text, b.as_markup())


@router.callback_query(ClanMenu.filter(F.action == "boost_buy"))
async def cb_boost_buy(query: CallbackQuery, callback_data: ClanMenu) -> None:
    await safe_answer(query)
    async with AsyncSessionLocal() as session:
        user = (await session.execute(select(User).where(User.telegram_id == query.from_user.id))).scalar_one_or_none()
        result = await buy_clan_boost(session, user, callback_data.value)
        if not result.ok:
            return await safe_answer(query, f"❌ {result.reason}", show_alert=True)
    await safe_render(query, "✅ Буст куплен", get_manage_menu("leader"))


def _garage_keyboard() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="🏎 Прокачать болид", callback_data=ClanMenu(action="garage_upgrade", value="bolide").pack())
    b.button(text="🏁 Прокачать пилота", callback_data=ClanMenu(action="garage_upgrade", value="pilot").pack())
    b.button(text="🔙 Назад", callback_data=ClanMenu(action="menu").pack())
    b.adjust(1)
    return b.as_markup()


async def _show_garage(query: CallbackQuery) -> None:
    async with AsyncSessionLocal() as session:
        user = (await session.execute(select(User).where(User.telegram_id == query.from_user.id))).scalar_one_or_none()
        profile = await get_racing_profile(session, user.id)
    bolide = profile["bolide"]
    pilot = profile["pilot"]
    text = (
        f"🏎 <b>Мой гараж</b>\n\n"
        f"⚡ Сила состава: <b>{profile['power']}</b>\n\n"
        f"🏎 {bolide['name']}: ур. <b>{bolide['level']}</b>/{bolide['max_level']}\n"
        f"Следующая прокачка: {bolide['upgrade_cost']:,} монет\n\n"
        f"🏁 {pilot['name']}: ур. <b>{pilot['level']}</b>/{pilot['max_level']}\n"
        f"Следующая прокачка: {pilot['upgrade_cost']:,} монет\n\n"
        "Прокачка списывается с казны клана, а без клана — с личного баланса.\n"
        "Сила болида и пилота увеличивает награды за уровни клана."
    )
    await safe_render(query, text, _garage_keyboard())


@router.callback_query(ClanMenu.filter(F.action == "garage"))
async def cb_garage(query: CallbackQuery) -> None:
    await safe_answer(query)
    await _show_garage(query)


@router.callback_query(ClanMenu.filter(F.action == "garage_upgrade"))
async def cb_garage_upgrade(query: CallbackQuery, callback_data: ClanMenu) -> None:
    await safe_answer(query)
    async with AsyncSessionLocal() as session:
        user = (await session.execute(select(User).where(User.telegram_id == query.from_user.id))).scalar_one_or_none()
        result = await upgrade_racing_part(session, user, callback_data.value)
        if not result.ok:
            return await safe_answer(query, f"❌ {result.reason}", show_alert=True)
    await _show_garage(query)
