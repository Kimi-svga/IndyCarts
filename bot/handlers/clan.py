"""Кланы 2.0: Кубок конструкторов, суточная норма, спонсоры + старые фичи."""

from datetime import datetime

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder
from sqlalchemy import func, select

from bot.keyboards.clan import (
    ClanMenu, get_clan_menu, get_create_cancel, get_create_confirm,
    get_cup_menu, get_no_clan_menu, get_manage_menu, get_members_menu,
    get_invites_menu, get_invite_actions, get_search_cancel,
    get_leave_confirm, get_disband_confirm, get_kick_confirm,
)
from bot.keyboards.main import MainMenu
from bot.utils.stable import safe_answer, safe_render
from core.constants import (
    CLAN_DAILY_TASKS, CLAN_MAX_LEVEL, CLAN_ROLE_EMOJI,
    CLAN_ROLE_NAMES, CLAN_SPONSORS,
)
from core.logger import setup_logger
from db.models import Clan, ClanInvite, ClanMember, User
from db.session import AsyncSessionLocal
from services.clan import (
    accept_invite, create_invite, decline_invite, deposit,
    get_clan_member_count, get_clan_members, get_pending_invites,
    get_user_clan, kick_member, leave_clan, search_clans, set_role,
)

router = Router()
logger = setup_logger()


class ClanState(StatesGroup):
    waiting_name = State()
    waiting_tag = State()
    waiting_deposit = State()
    waiting_invite = State()  # для ввода юзернейма при приглашении
    waiting_search = State()  # для поиска кланов


# ═════════════════════════════════════════════
# ГЛАВНЫЙ ЭКРАН
# ═════════════════════════════════════════════

@router.callback_query(MainMenu.filter(F.action == "clans"))
async def cb_clans(query: CallbackQuery, state: FSMContext) -> None:
    await safe_answer(query)
    await state.clear()

    async with AsyncSessionLocal() as session:
        user = (await session.execute(
            select(User).where(User.telegram_id == query.from_user.id)
        )).scalar_one_or_none()
        if user is None:
            return

        clan, member = await get_user_clan(session, user.id)

        if clan is None:
            pending = await get_pending_invites(session, user.id)
            invites_line = f"\n\n📨 <b>Приглашений: {len(pending)}</b>" if pending else ""
            
            text = (
                "🏎 <b>Кубок Конструкторов</b>\n\n"
                "Создай свою гоночную команду!\n"
                "Качай суточную норму, получай очки, привлекай спонсоров.\n"
                f"💰 Создание: <b>Бесплатно</b>{invites_line}"
            )
            # get_no_clan_menu должен иметь кнопки: Создать, Поиск, Приглашения (если есть)
            await safe_render(query, text, get_no_clan_menu())
            return

        count = await get_clan_member_count(session, clan.id)
        sp = CLAN_SPONSORS.get(min(clan.level, 5), CLAN_SPONSORS[1])
        sp_text = f"🤝 Спонсор: <b>{clan.sponsor_name}</b> (бонус: {sp['bonus']} +{sp['value']})"

        text = (
            f"🏎 <b>[{clan.tag}] {clan.name}</b>\n"
            f"📝 <i>{clan.description or 'Без описания'}</i>\n\n"
            f"⭐ Уровень: <b>{clan.level}</b>/{CLAN_MAX_LEVEL}\n"
            f"📈 XP: <b>{clan.xp:,}</b>\n"
            f"🏆 Очки недели: <b>{clan.weekly_score}</b>\n"
            f"💰 Бюджет: <b>{clan.treasury:,}</b>\n"
            f"👥 Состав: <b>{count}</b>\n"
            f"{sp_text}\n\n"
            f"👤 Твоя роль: {CLAN_ROLE_EMOJI.get(member.role, '👤')} {CLAN_ROLE_NAMES.get(member.role, member.role)}"
        )
        await safe_render(query, text, get_clan_menu(member.role))


@router.callback_query(ClanMenu.filter(F.action == "menu"))
async def cb_menu(query: CallbackQuery, state: FSMContext) -> None:
    await safe_answer(query)
    await cb_clans(query, state)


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
    text = (
        f"🏎 <b>Проверь данные</b>\n\n"
        f"Название: {data['name']}\n"
        f"Тег: [{tag}]\n\n"
        f"Создать команду? (Бесплатно)"
    )
    await message.answer(text, reply_markup=get_create_confirm(), parse_mode="HTML")


@router.callback_query(ClanMenu.filter(F.action == "create_confirm"))
async def cb_create_confirm(query: CallbackQuery, state: FSMContext) -> None:
    await safe_answer(query)
    data = await state.get_data()
    await state.clear()

    async with AsyncSessionLocal() as session:
        user = (await session.execute(select(User).where(User.telegram_id == query.from_user.id))).scalar_one_or_none()
        existing, _ = await get_user_clan(session, user.id)
        if existing:
            return await safe_render(query, "❌ Ты уже в клане", get_clan_menu("member"))
        
        dup = (await session.execute(select(Clan).where((Clan.name == data["name"]) | (Clan.tag == data["tag"])))).scalar_one_or_none()
        if dup:
            return await safe_render(query, "❌ Название или тег заняты", get_no_clan_menu())

        clan = Clan(name=data["name"], tag=data["tag"], owner_id=user.id, weekly_score=0, sponsor_name=CLAN_SPONSORS[1]["name"])
        session.add(clan)
        await session.flush()
        session.add(ClanMember(clan_id=clan.id, user_id=user.id, role="leader"))
        await session.commit()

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
    for clan, count in results:
        b.button(text=f"[{clan.tag}] {clan.name} · {count} 👥", callback_data=ClanMenu(action="view", clan_id=clan.id).pack())
    b.button(text="🔙 Назад", callback_data=ClanMenu(action="menu").pack())
    b.adjust(1)
    await message.answer("🔍 <b>Результаты поиска:</b>", reply_markup=b.as_markup(), parse_mode="HTML")


@router.callback_query(ClanMenu.filter(F.action == "view"))
async def cb_view_clan(query: CallbackQuery, callback_data: ClanMenu) -> None:
    await safe_answer(query)
    async with AsyncSessionLocal() as session:
        clan = await session.get(Clan, callback_data.clan_id)
        if not clan or not clan.is_active:
            return await safe_answer(query, "❌ Клан не найден", show_alert=True)
        count = await get_clan_member_count(session, clan.id)

    text = (
        f"🏎 <b>[{clan.tag}] {clan.name}</b>\n"
        f"📝 <i>{clan.description or 'Без описания'}</i>\n\n"
        f"⭐ Уровень: <b>{clan.level}</b>/{CLAN_MAX_LEVEL}\n"
        f"👥 Состав: <b>{count}</b>\n"
        f"🏆 Очки недели: <b>{clan.weekly_score}</b>"
    )
    b = InlineKeyboardBuilder()
    b.button(text="📨 Подать заявку", callback_data=ClanMenu(action="join", clan_id=clan.id).pack())
    b.button(text="🔙 Назад", callback_data=ClanMenu(action="menu").pack())
    await safe_render(query, text, b.as_markup())


# ═════════════════════════════════════════════
# СУТОЧНАЯ НОРМА И КУБОК
# ═════════════════════════════════════════════

@router.callback_query(ClanMenu.filter(F.action == "daily"))
async def cb_daily(query: CallbackQuery) -> None:
    await safe_answer(query)
    async with AsyncSessionLocal() as session:
        user = (await session.execute(select(User).where(User.telegram_id == query.from_user.id))).scalar_one_or_none()
        clan, member = await get_user_clan(session, user.id)
        if not clan:
            return await safe_render(query, "❌ Ты не в клане", get_no_clan_menu())

        today = datetime.utcnow().date()
        if member.last_daily_reset is None or member.last_daily_reset.date() < today:
            member.daily_score = 0
            member.last_daily_reset = datetime.utcnow()
            await session.commit()

    text = "📋 <b>Суточная норма команды</b>\n\n"
    for _, task in CLAN_DAILY_TASKS.items():
        text += f"• {task['name']} (макс. {task['score']} очков)\n"

    text += f"\n🔥 Твой вклад сегодня: <b>{member.daily_score}</b> очков\n🏆 Очки идут в общую копилку команды."
    b = InlineKeyboardBuilder()
    b.button(text="🔙 Назад", callback_data=ClanMenu(action="menu").pack())
    await safe_render(query, text, b.as_markup())


@router.callback_query(ClanMenu.filter(F.action == "cup"))
async def cb_cup(query: CallbackQuery) -> None:
    await safe_answer(query)
    await safe_render(query, "🏆 <b>Кубок Конструкторов</b>\n\nСоревнование команд по очкам за неделю.\nТоп-10 получают награды.", get_cup_menu())


@router.callback_query(ClanMenu.filter(F.action == "cup_top"))
async def cb_cup_top(query: CallbackQuery) -> None:
    await safe_answer(query)
    async with AsyncSessionLocal() as session:
        top = (await session.execute(
            select(Clan, func.count(ClanMember.id).label("cnt"))
            .join(ClanMember, Clan.id == ClanMember.clan_id)
            .where(Clan.is_active == True)
            .group_by(Clan.id)
            .order_by(Clan.weekly_score.desc())
            .limit(10)
        )).all()

    text = "🏆 <b>Топ-10 команд (Неделя)</b>\n\n"
    medals = ["🥇", "🥈", "🥉"]
    for i, (c, _) in enumerate(top):
        medal = medals[i] if i < 3 else f"{i + 1}."
        text += f"{medal} <b>[{c.tag}]</b> {c.name} — {c.weekly_score} оч.\n"

    b = InlineKeyboardBuilder()
    b.button(text="🔙 Назад", callback_data=ClanMenu(action="cup").pack())
    await safe_render(query, text, b.as_markup())


@router.callback_query(ClanMenu.filter(F.action == "sponsor"))
async def cb_sponsor(query: CallbackQuery) -> None:
    await safe_answer(query)
    async with AsyncSessionLocal() as session:
        user = (await session.execute(select(User).where(User.telegram_id == query.from_user.id))).scalar_one_or_none()
        clan, _ = await get_user_clan(session, user.id)
    
    text = f"🤝 <b>Спонсоры команды</b>\n\nТекущий: <b>{clan.sponsor_name}</b>\n\n"
    for lvl, data in CLAN_SPONSORS.items():
        status = "✅" if clan.level >= lvl else "🔒"
        text += f"{status} {lvl} ур. — {data['name']} (+{data['value']} к {data['bonus']})\n"

    b = InlineKeyboardBuilder()
    b.button(text="🔙 Назад", callback_data=ClanMenu(action="cup").pack())
    await safe_render(query, text, b.as_markup())


# ═════════════════════════════════════════════
# УПРАВЛЕНИЕ И ВКЛАД
# ═════════════════════════════════════════════

@router.callback_query(ClanMenu.filter(F.action == "manage"))
async def cb_manage(query: CallbackQuery) -> None:
    await safe_answer(query)
    async with AsyncSessionLocal() as session:
        user = (await session.execute(select(User).where(User.telegram_id == query.from_user.id))).scalar_one_or_none()
        clan, member = await get_user_clan(session, user.id)

    if not clan or member.role not in ("leader", "officer"):
        return await safe_answer(query, "⛔ Нет доступа", show_alert=True)

    await safe_render(query, f"⚙️ <b>Управление [{clan.tag}]</b>\n\nВыбери действие:", get_manage_menu(member.role))


@router.callback_query(ClanMenu.filter(F.action == "members"))
async def cb_members(query: CallbackQuery) -> None:
    await safe_answer(query)
    async with AsyncSessionLocal() as session:
        user = (await session.execute(select(User).where(User.telegram_id == query.from_user.id))).scalar_one_or_none()
        clan, _ = await get_user_clan(session, user.id)
        members = await get_clan_members(session, clan.id)

    text = f"👥 <b>Состав [{clan.tag}]</b>\n\n"
    for m, u in members:
        emoji = CLAN_ROLE_EMOJI.get(m.role, "👤")
        text += f"{emoji} <b>@{u.username}</b> — вклад: {m.contribution:,}\n"

    b = InlineKeyboardBuilder()
    b.button(text="🔙 Назад", callback_data=ClanMenu(action="manage").pack())
    await safe_render(query, text, b.as_markup())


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
        ok, reason = await deposit(session, user, amount)
        if not ok:
            return await message.answer(f"❌ {reason}")

        clan, member = await get_user_clan(session, user.id)
        task = CLAN_DAILY_TASKS["deposit"]
        pts = min(task["score"], int(amount / task["limit"] * task["score"]))
        member.daily_score += pts
        clan.weekly_score += pts
        await session.commit()

    await message.answer(f"✅ Внесено {amount:,} монет!\n📈 Команда получила +{pts} очков.", parse_mode="HTML")


@router.callback_query(ClanMenu.filter(F.action == "leaderboard"))
async def cb_leaderboard(query: CallbackQuery) -> None:
    await safe_answer(query)
    async with AsyncSessionLocal() as session:
        user = (await session.execute(select(User).where(User.telegram_id == query.from_user.id))).scalar_one_or_none()
        clan, me = await get_user_clan(session, user.id)
        members = await get_clan_members(session, clan.id)

    members.sort(key=lambda x: x[0].contribution, reverse=True)
    text = f"📊 <b>Позиция в [{clan.tag}]</b>\n\n"
    medals = ["🥇", "🥈", "🥉"]
    my_rank = 0
    diff = 0

    for i, (m, u) in enumerate(members):
        rank = i + 1
        if u.id == user.id: my_rank = rank
        if rank == my_rank - 1: diff = m.contribution - me.contribution
        mark = " 👈 <b>(Ты)</b>" if u.id == user.id else ""
        prefix = medals[i] if i < 3 else f"{rank}."
        text += f"{prefix} @{u.username} — {m.contribution:,}{mark}\n"

    text += "\n━━━━━━━━━━━━━━━━━━\n"
    if my_rank == 1:
        text += "👑 <b>Ты лидер команды!</b>"
    elif my_rank > 1:
        text += f"🎯 До {my_rank - 1} места: <b>{diff:,}</b> монет."

    b = InlineKeyboardBuilder()
    b.button(text="🔙 Назад", callback_data=ClanMenu(action="menu").pack())
    await safe_render(query, text, b.as_markup())


# ═════════════════════════════════════════════
# ПРИГЛАШЕНИЯ, КИК, ВЫХОД
# ═════════════════════════════════════════════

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
        
        if member.role not in ("leader", "officer"):
            return await message.answer("❌ Нет прав")

        target = (await session.execute(select(User).where(User.username_normalized == target_name))).scalar_one_or_none()
        if not target:
            return await message.answer(f"❌ @{target_name} не найден")

        ok, reason = await create_invite(session, clan, member, target)
        if not ok:
            return await message.answer(f"❌ {reason}")

        target_tg = target.telegram_id
        
    await message.answer(f"✅ Приглашение отправлено @{target_name}")
    try:
        await message.bot.send_message(target_tg, f"📨 Тебя пригласили в клан [{clan.tag}]! Зайди в раздел Кланы.", parse_mode="HTML")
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
        ok, reason = await leave_clan(session, user)
        if not ok:
            return await safe_answer(query, f"❌ {reason}", show_alert=True)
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
        if not clan or member.role != "leader":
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
        ok, reason = await kick_member(session, clan, member, callback_data.user_id)
        if not ok:
            return await safe_answer(query, f"❌ {reason}", show_alert=True)
    await safe_render(query, "✅ Участник исключён", get_manage_menu(member.role))
