"""Кланы 2.0: Кубок конструкторов, суточная норма, спонсоры (бесплатные)."""
from datetime import datetime

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder
from sqlalchemy import func, select

from bot.keyboards.clan import (
    ClanMenu, get_clan_menu, get_create_cancel, get_create_confirm,
    get_cup_menu, get_no_clan_menu,
)
from bot.keyboards.main import MainMenu
from bot.utils.stable import safe_answer, safe_render
from core.constants import (
    CLAN_DAILY_TASKS, CLAN_MAX_LEVEL, CLAN_ROLE_EMOJI,
    CLAN_ROLE_NAMES, CLAN_SPONSORS,
)
from core.logger import setup_logger
from db.models import Clan, ClanMember, User
from db.session import AsyncSessionLocal
from services.clan import (
    deposit, get_clan_member_count, get_clan_members, get_user_clan,
)

router = Router()
logger = setup_logger()


class ClanState(StatesGroup):
    waiting_name = State()
    waiting_tag = State()
    waiting_deposit = State()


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
            text = (
                "🏎 <b>Кубок Конструкторов</b>\n\n"
                "Создай свою гоночную команду!\n"
                "Качай суточную норму, получай очки, привлекай спонсоров.\n\n"
                "💰 Создание: <b>Бесплатно</b>"
            )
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
# СОЗДАНИЕ (БЕСПЛАТНО)
# ═════════════════════════════════════════════

@router.callback_query(ClanMenu.filter(F.action == "create_start"))
async def cb_create_start(query: CallbackQuery, state: FSMContext) -> None:
    await safe_answer(query)
    await state.set_state(ClanState.waiting_name)
    await safe_render(
        query,
        "🏎 <b>Шаг 1/2: Название команды</b>\n\n(3–24 символа):",
        get_create_cancel(),
    )


@router.message(ClanState.waiting_name, F.text)
async def handle_name(message: Message, state: FSMContext) -> None:
    name = message.text.strip()
    if not (3 <= len(name) <= 24):
        return await message.answer("❌ От 3 до 24 символов")

    await state.update_data(name=name)
    await state.set_state(ClanState.waiting_tag)
    await message.answer(
        f"✅ {name}\n\n<b>Шаг 2/2: Тег команды</b>\n(2–4 буквы A-Z):",
        parse_mode="HTML",
    )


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
        user = (await session.execute(
            select(User).where(User.telegram_id == query.from_user.id)
        )).scalar_one_or_none()
        if user is None:
            return

        existing, _ = await get_user_clan(session, user.id)
        if existing:
            return await safe_render(query, "❌ Ты уже в клане", get_clan_menu("member"))

        dup = (await session.execute(
            select(Clan).where(
                (Clan.name == data["name"]) | (Clan.tag == data["tag"])
            )
        )).scalar_one_or_none()
        if dup:
            return await safe_render(query, "❌ Название или тег заняты", get_no_clan_menu())

        clan = Clan(
            name=data["name"],
            tag=data["tag"],
            description=None,
            owner_id=user.id,
            weekly_score=0,
            sponsor_name=CLAN_SPONSORS[1]["name"],
        )
        session.add(clan)
        await session.flush()

        session.add(ClanMember(clan_id=clan.id, user_id=user.id, role="leader"))
        await session.commit()

    await safe_render(
        query,
        "🎉 <b>Команда создана! Добро пожаловать в Кубок Конструкторов.</b>",
        get_clan_menu("leader"),
    )


# ═════════════════════════════════════════════
# СУТОЧНАЯ НОРМА
# ═════════════════════════════════════════════

@router.callback_query(ClanMenu.filter(F.action == "daily"))
async def cb_daily(query: CallbackQuery) -> None:
    await safe_answer(query)

    async with AsyncSessionLocal() as session:
        user = (await session.execute(
            select(User).where(User.telegram_id == query.from_user.id)
        )).scalar_one_or_none()
        if user is None:
            return

        clan, member = await get_user_clan(session, user.id)
        if clan is None or member is None:
            return await safe_render(query, "❌ Ты не в клане", get_no_clan_menu())

        today = datetime.utcnow().date()
        if member.last_daily_reset is None or member.last_daily_reset.date() < today:
            member.daily_score = 0
            member.last_daily_reset = datetime.utcnow()
            await session.commit()

    text = "📋 <b>Суточная норма команды</b>\n\n"
    for _, task in CLAN_DAILY_TASKS.items():
        text += f"• {task['name']} (макс. {task['score']} очков)\n"

    text += (
        f"\n🔥 Твой вклад сегодня: <b>{member.daily_score}</b> очков\n"
        f"🏆 Очки идут в общую копилку команды (Кубок Конструкторов)."
    )

    b = InlineKeyboardBuilder()
    b.button(text="🔙 Назад", callback_data=ClanMenu(action="menu").pack())
    await safe_render(query, text, b.as_markup())


# ═════════════════════════════════════════════
# КУБОК КОНСТРУКТОРОВ
# ═════════════════════════════════════════════

@router.callback_query(ClanMenu.filter(F.action == "cup"))
async def cb_cup(query: CallbackQuery) -> None:
    await safe_answer(query)
    text = (
        "🏆 <b>Кубок Конструкторов</b>\n\n"
        "Соревнование команд по очкам за неделю.\n"
        "Топ-10 команд получают награды.\n\n"
        "Выбери раздел:"
    )
    await safe_render(query, text, get_cup_menu())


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

    for i, (c, _cnt) in enumerate(top):
        medal = medals[i] if i < 3 else f"{i + 1}."
        text += f"{medal} <b>[{c.tag}]</b> {c.name} — {c.weekly_score} оч.\n"

    b = InlineKeyboardBuilder()
    b.button(text="🔙 Назад", callback_data=ClanMenu(action="cup").pack())
    await safe_render(query, text, b.as_markup())


@router.callback_query(ClanMenu.filter(F.action == "sponsor"))
async def cb_sponsor(query: CallbackQuery) -> None:
    await safe_answer(query)

    async with AsyncSessionLocal() as session:
        user = (await session.execute(
            select(User).where(User.telegram_id == query.from_user.id)
        )).scalar_one_or_none()
        if user is None:
            return
        clan, _ = await get_user_clan(session, user.id)
        if clan is None:
            return await safe_render(query, "❌ Ты не в клане", get_no_clan_menu())

    text = f"🤝 <b>Спонсоры команды</b>\n\nТекущий: <b>{clan.sponsor_name}</b>\n\n"
    text += "Спонсоры меняются при повышении уровня клана:\n"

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
    await safe_render(
        query,
        "💰 <b>Введи сумму вклада в казну:</b>",
        get_create_cancel(),
    )


@router.message(ClanState.waiting_deposit, F.text)
async def handle_deposit(message: Message, state: FSMContext) -> None:
    try:
        amount = int(message.text.strip())
        if amount <= 0:
            raise ValueError
    except ValueError:
        return await message.answer("❌ Введи положительное число")

    await state.clear()

    async with AsyncSessionLocal() as session:
        user = (await session.execute(
            select(User).where(User.telegram_id == message.from_user.id)
        )).scalar_one_or_none()
        if user is None:
            return

        ok, reason = await deposit(session, user, amount)
        if not ok:
            return await message.answer(f"❌ {reason}")

        clan, member = await get_user_clan(session, user.id)
        if clan and member:
            task = CLAN_DAILY_TASKS["deposit"]
            pts = min(task["score"], int(amount / task["limit"] * task["score"]))
            member.daily_score += pts
            clan.weekly_score += pts
            await session.commit()
        else:
            pts = 0

    await message.answer(
        f"✅ Внесено {amount:,} монет!\n📈 Команда получила +{pts} очков в Кубок.",
        parse_mode="HTML",
    )


@router.callback_query(ClanMenu.filter(F.action == "leaderboard"))
async def cb_leaderboard(query: CallbackQuery) -> None:
    await safe_answer(query)

    async with AsyncSessionLocal() as session:
        user = (await session.execute(
            select(User).where(User.telegram_id == query.from_user.id)
        )).scalar_one_or_none()
        if user is None:
            return

        clan, me = await get_user_clan(session, user.id)
        if clan is None or me is None:
            return await safe_render(query, "❌ Ты не в клане", get_no_clan_menu())

        members = await get_clan_members(session, clan.id)

    members.sort(key=lambda x: x[0].contribution, reverse=True)

    text = f"📊 <b>Позиция в [{clan.tag}]</b>\n\n"
    medals = ["🥇", "🥈", "🥉"]
    my_rank = 0
    diff = 0

    for i, (m, u) in enumerate(members):
        rank = i + 1
        if u.id == user.id:
            my_rank = rank
        if rank == my_rank - 1:
            diff = m.contribution - me.contribution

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
