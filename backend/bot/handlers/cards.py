"""Обработчики карт: коллекция, дроп, трейды, продажа, слияние, хранилище."""

from datetime import datetime, timedelta

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder
from sqlalchemy import func, select, distinct

from backend.bot.keyboards.cards import (
    CardsFilter, CardsMenu, get_cards_menu, get_filter_menu, get_merge_menu,
    get_collection_menu, get_drop_menu, get_craft_menu, get_stats_menu,
)
from backend.bot.keyboards.main import MainMenu
from backend.bot.utils.stable import safe_answer, safe_render
from backend.core.config import settings
from backend.core.constants import MARKET_FEE, RARITY_EMOJI, RARITY_NAMES
from backend.db.models import Card, User, UserCard
from backend.db.session import AsyncSessionLocal
from backend.services.clan import get_clan_bonuses, get_user_clan, award_clan_score
from backend.services.drop import Drop
from backend.services.economy import format_change, get_price_change
from backend.services.merge import merge_cards
from backend.services.stats import format_ownership, get_ownership, get_rarest_cards

router = Router()
COLLECTION_ROW_SIZE = 5


class TradeState(StatesGroup):
    waiting_username = State()


class StorageState(StatesGroup):
    waiting_count = State()
    waiting_return = State()


# ═════════════════════════════════════════════
# МЕНЮ КАРТ (ПОДМЕНЮ)
# ═════════════════════════════════════════════

@router.callback_query(MainMenu.filter(F.action == "cards"))
async def cb_cards(query: CallbackQuery) -> None:
    await safe_answer(query)
    await safe_render(query, "🃏 <b>Карты</b>", get_cards_menu())


@router.callback_query(CardsMenu.filter(F.action == "back_to_cards"))
async def cb_cards_back(query: CallbackQuery) -> None:
    await safe_answer(query)
    await safe_render(query, "🃏 <b>Карты</b>", get_cards_menu())


@router.callback_query(CardsMenu.filter(F.action == "menu_collection"))
async def cb_menu_collection(query: CallbackQuery) -> None:
    await safe_answer(query)
    await safe_render(query, "🃏 <b>Моя коллекция</b>\n\nВыбери действие:", get_collection_menu())


@router.callback_query(CardsMenu.filter(F.action == "menu_drop"))
async def cb_menu_drop(query: CallbackQuery) -> None:
    await safe_answer(query)
    await safe_render(query, "🎴 <b>Дроп карт</b>\n\nВыбери количество:", get_drop_menu())


@router.callback_query(CardsMenu.filter(F.action == "menu_craft"))
async def cb_menu_craft(query: CallbackQuery) -> None:
    await safe_answer(query)
    await safe_render(query, "🛠 <b>Крафт и Слияние</b>\n\nВыбери действие:", get_craft_menu())


@router.callback_query(CardsMenu.filter(F.action == "menu_stats"))
async def cb_menu_stats(query: CallbackQuery) -> None:
    await safe_answer(query)
    await safe_render(query, "🏆 <b>Рейтинги и Топы</b>\n\nВыбери действие:", get_stats_menu())


# ═════════════════════════════════════════════
# КОЛЛЕКЦИЯ + ФИЛЬТРЫ
# ═════════════════════════════════════════════

async def _get_all_teams() -> list:
    """Достает уникальные команды из БД."""
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(distinct(Card.team)).where(Card.team.is_not(None), Card.team != "").order_by(Card.team)
        )
        return [row[0] for row in result.all()]


async def _get_grouped_cards(user_id: int, rarity: str = "all", team: str = "", show_dupes: bool = False) -> list:
    async with AsyncSessionLocal() as session:
        stmt = (
            select(
                Card,
                func.count(UserCard.id).label("count"),
                func.min(UserCard.id).label("first_uc_id"),
            )
            .join(UserCard, UserCard.card_id == Card.id)
            .where(
                UserCard.user_id == user_id,
                UserCard.in_storage == False,
            )
            .group_by(Card.id)
            .order_by(Card.rarity, Card.name)
        )

        if rarity != "all":
            stmt = stmt.where(Card.rarity == rarity)
        if team:
            stmt = stmt.where(Card.team == team)
        if show_dupes:
            stmt = stmt.having(func.count(UserCard.id) > 1)

        return (await session.execute(stmt)).all()


@router.callback_query(CardsMenu.filter(F.action == "my"))
async def cb_my(query: CallbackQuery) -> None:
    await safe_answer(query)
    
    async with AsyncSessionLocal() as session:
        user = (await session.execute(
            select(User).where(User.telegram_id == query.from_user.id)
        )).scalar_one_or_none()
        if not user:
            return await safe_render(query, "❌ Сначала /start")
        user_id = user.id

    rows = await _get_grouped_cards(user_id, rarity="all")
    
    if not rows:
        return await safe_render(query, "🃏 <b>Коллекция пуста</b>", get_cards_menu())
        
    await show_card(query, rows, 0, "all")


@router.callback_query(F.data == "open_filters")
async def cb_open_filters(query: CallbackQuery) -> None:
    await safe_answer(query)
    teams = await _get_all_teams()
    await safe_render(query, "⚙️ <b>Фильтры</b>\n\nВыбери, что показать:", get_filter_menu(teams))


@router.callback_query(F.data == "reset_filters")
async def cb_reset_filters(query: CallbackQuery) -> None:
    await safe_answer(query)
    await cb_my(query)


@router.callback_query(CardsFilter.filter())
async def cb_filter(query: CallbackQuery, callback_data: CardsFilter) -> None:
    await safe_answer(query)
    
    async with AsyncSessionLocal() as session:
        user = (await session.execute(
            select(User).where(User.telegram_id == query.from_user.id)
        )).scalar_one_or_none()

        if user is None:
            return await safe_render(query, "❌ Сначала /start")
        user_id = user.id

    rows = await _get_grouped_cards(
        user_id, 
        rarity=callback_data.rarity, 
        team=callback_data.team, 
        show_dupes=callback_data.show_dupes
    )

    if not rows:
        teams = await _get_all_teams()
        await safe_render(
            query,
            "🃏 <b>Ничего не найдено</b>\n\nПопробуй другой фильтр.",
            get_filter_menu(teams),
        )
        return

    await show_card(query, rows, 0, callback_data.rarity, callback_data.team, callback_data.show_dupes)


def _collection_strip(rows: list, index: int, filter_suffix: str) -> InlineKeyboardMarkup:
    start = max(0, min(index - COLLECTION_ROW_SIZE // 2, len(rows) - COLLECTION_ROW_SIZE))
    end = min(start + COLLECTION_ROW_SIZE, len(rows))
    builder = InlineKeyboardBuilder()

    for row_index in range(start, end):
        card = rows[row_index][0]
        emoji = RARITY_EMOJI.get(card.rarity, "⚪")
        name = card.name if len(card.name) <= 8 else f"{card.name[:7]}…"
        prefix = "▶ " if row_index == index else ""
        builder.button(
            text=f"{prefix}{emoji} {name}",
            callback_data=f"nav_{row_index}|{filter_suffix}",
        )

    builder.adjust(COLLECTION_ROW_SIZE)
    return builder.as_markup()


def _join_keyboards(*markups: InlineKeyboardMarkup) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        row
        for markup in markups
        for row in markup.inline_keyboard
    ])


async def show_card(query: CallbackQuery, rows: list, index: int, rarity: str = "all", team: str = "", show_dupes: bool = False) -> None:
    if index < 0:
        index = 0
    if index >= len(rows):
        index = len(rows) - 1

    card, count, first_uc_id = rows[index]
    emoji = RARITY_EMOJI.get(card.rarity, "⚪")

    async with AsyncSessionLocal() as session:
        change = await get_price_change(session, card.id, hours=24)
        ownership = await get_ownership(session, card.id)
        uc = await session.get(UserCard, first_uc_id) if first_uc_id else None

    is_craftable = uc.is_craft if uc else True
    in_storage = uc.in_storage if uc else False

    change_text = format_change(change)
    ownership_text = format_ownership(ownership)

    limit_text = ""
    if card.max_supply is not None:
        limit_text = f"\n📜 Тираж: <b>{card.issued}/{card.max_supply}</b>"

    count_text = f" ×<b>{count}</b>" if count > 1 else ""

    text = (
        f"🃏 <b>{card.name}</b>{count_text}\n"
        f"Редкость: {RARITY_NAMES[card.rarity]} {emoji}\n"
        f"Команда: {card.team or '—'}\n"
        f"Цена: <b>{card.current_price:,}</b> {change_text}{limit_text}\n"
        f"{ownership_text}\n\n"
        f"Карта <b>{index + 1}</b> из <b>{len(rows)}</b>"
    )

    filter_suffix = f"{rarity}|{team}|{int(show_dupes)}"

    strip = _collection_strip(rows, index, filter_suffix)

    navigation = InlineKeyboardBuilder()
    if index > 0:
        navigation.button(text="⏮", callback_data=f"nav_0|{filter_suffix}")
        navigation.button(text="⬅️", callback_data=f"nav_{index - 1}|{filter_suffix}")
    navigation.button(text=f"{index + 1}/{len(rows)}", callback_data="noop")
    if index < len(rows) - 1:
        navigation.button(text="➡️", callback_data=f"nav_{index + 1}|{filter_suffix}")
        navigation.button(text="⏭", callback_data=f"nav_{len(rows) - 1}|{filter_suffix}")
    navigation.adjust(COLLECTION_ROW_SIZE)

    actions = InlineKeyboardBuilder()
    actions.button(text="📊", callback_data=f"idx_{card.id}")
    actions.button(text="🎁", callback_data=f"trd_{first_uc_id}")
    if count > 1:
        actions.button(text="💰1", callback_data=f"sll_{first_uc_id}")
        actions.button(text=f"💰×{count}", callback_data=f"sllall_{card.id}_{rarity}")
        actions.adjust(4)
    else:
        actions.button(text="💰", callback_data=f"sll_{first_uc_id}")
        actions.adjust(3)

    utilities = InlineKeyboardBuilder()
    utilities.button(text="⚙️", callback_data="open_filters")
    has_filters = rarity != "all" or team or show_dupes
    if has_filters:
        utilities.button(text="🔄", callback_data="reset_filters")

    if in_storage:
        utilities.button(text="📤", callback_data=f"storagereturn_{first_uc_id}")
    else:
        utilities.button(text="📦", callback_data=f"storagetoggle_{first_uc_id}")
    utilities.button(text="🔙", callback_data=CardsMenu(action="menu_collection"))
    utilities.adjust(4 if has_filters else 3)

    markup = _join_keyboards(
        strip,
        navigation.as_markup(),
        actions.as_markup(),
        utilities.as_markup(),
    )
    await safe_render(query, text, markup, photo_file_id=card.image_file_id)


@router.callback_query(F.data.startswith("nav_"))
async def cb_card_nav(query: CallbackQuery) -> None:
    await safe_answer(query)
    
    data = query.data.replace("nav_", "")
    index_str, filter_str = data.split("|", 1)
    index = int(index_str)
    
    rarity, team, show_dupes_str = filter_str.split("|")
    show_dupes = bool(int(show_dupes_str))
    
    async with AsyncSessionLocal() as session:
        user = (await session.execute(
            select(User).where(User.telegram_id == query.from_user.id)
        )).scalar_one_or_none()
        if not user:
            return
        user_id = user.id

    rows = await _get_grouped_cards(user_id, rarity, team, show_dupes)

    if not rows:
        return await safe_render(query, "🃏 <b>Нет карт</b>", get_cards_menu())

    await show_card(query, rows, index, rarity, team, show_dupes)


# ═════════════════════════════════════════════
# ХРАНИЛИЩЕ
# ═════════════════════════════════════════════

@router.callback_query(F.data.startswith("storagetoggle_"))
async def cb_storage_add(query: CallbackQuery, state: FSMContext) -> None:
    await safe_answer(query)
    uc_id = int(query.data.replace("storagetoggle_", ""))
    
    async with AsyncSessionLocal() as session:
        uc = await session.get(UserCard, uc_id)
        if not uc:
            return await safe_answer(query, "❌ Карта не найдена", show_alert=True)
        
        user = (await session.execute(
            select(User).where(User.telegram_id == query.from_user.id)
        )).scalar_one_or_none()
        
        if not user or uc.user_id != user.id:
            return await safe_answer(query, "❌ Это не твоя карта", show_alert=True)
        
        card = await session.get(Card, uc.card_id)
        card_name = card.name if card else "Карта"
        
        count = (await session.execute(
            select(func.count(UserCard.id)).where(
                UserCard.user_id == user.id,
                UserCard.card_id == uc.card_id,
                UserCard.in_storage == False
            )
        )).scalar() or 0
    
    if count <= 1:
        async with AsyncSessionLocal() as session:
            uc = await session.get(UserCard, uc_id)
            uc.in_storage = True
            uc.is_craft = False
            await session.commit()
        return await safe_answer(query, f"✅ Карта «{card_name}» перемещена в хранилище!", show_alert=True)
    
    await state.update_data(storage_uc_id=uc_id, storage_card_name=card_name, storage_max=count)
    await state.set_state(StorageState.waiting_count)
    
    b = InlineKeyboardBuilder()
    b.button(text="🔙 Отмена", callback_data="open_filters")
    await safe_render(
        query,
        f"📦 <b>В хранилище</b>\n\n"
        f"У тебя <b>{count}</b> карт «{card_name}».\n"
        f"Сколько переместить в хранилище?",
        b.as_markup()
    )


@router.message(StorageState.waiting_count, F.text)
async def handle_storage_count(message: Message, state: FSMContext) -> None:
    try:
        amount = int(message.text.strip())
    except ValueError:
        return await message.answer("❌ Введи число")
    
    data = await state.get_data()
    uc_id = data.get("storage_uc_id")
    card_name = data.get("storage_card_name")
    max_count = data.get("storage_max", 1)
    await state.clear()
    
    if amount < 1 or amount > max_count:
        return await message.answer(f"❌ Введи число от 1 до {max_count}")
    
    async with AsyncSessionLocal() as session:
        user = (await session.execute(
            select(User).where(User.telegram_id == message.from_user.id)
        )).scalar_one_or_none()
        
        if not user:
            return
        
        uc = await session.get(UserCard, uc_id)
        if not uc:
            return
        
        cards = (await session.execute(
            select(UserCard).where(
                UserCard.user_id == user.id,
                UserCard.card_id == uc.card_id,
                UserCard.in_storage == False
            ).limit(amount)
        )).scalars().all()
        
        for c in cards:
            c.in_storage = True
            c.is_craft = False
        
        await session.commit()
    
    await message.answer(f"✅ <b>{amount}</b> карт «{card_name}» перемещено в хранилище!")


@router.callback_query(F.data.startswith("storagereturn_"))
async def cb_storage_return(query: CallbackQuery) -> None:
    await safe_answer(query)
    uc_id = int(query.data.replace("storagereturn_", ""))
    
    async with AsyncSessionLocal() as session:
        uc = await session.get(UserCard, uc_id)
        if not uc:
            return await safe_answer(query, "❌ Карта не найдена", show_alert=True)
        
        user = (await session.execute(
            select(User).where(User.telegram_id == query.from_user.id)
        )).scalar_one_or_none()
        
        if not user or uc.user_id != user.id:
            return await safe_answer(query, "❌ Это не твоя карта", show_alert=True)
        
        card = await session.get(Card, uc.card_id)
        card_name = card.name if card else "Карта"
        
        uc.in_storage = False
        uc.is_craft = True
        await session.commit()
    
    await safe_answer(query, f"✅ Карта «{card_name}» возвращена в коллекцию!", show_alert=True)


@router.callback_query(CardsMenu.filter(F.action == "storage"))
async def cb_storage_menu(query: CallbackQuery, state: FSMContext) -> None:
    await safe_answer(query)
    
    async with AsyncSessionLocal() as session:
        user = (await session.execute(
            select(User).where(User.telegram_id == query.from_user.id)
        )).scalar_one_or_none()
        
        if not user:
            return await safe_render(query, "❌ Сначала /start")
        
        rows = (await session.execute(
            select(Card, UserCard.id)
            .join(UserCard, UserCard.card_id == Card.id)
            .where(UserCard.user_id == user.id, UserCard.in_storage == True)
            .limit(20)
        )).all()
    
    if not rows:
        return await safe_render(
            query, 
            "📦 <b>Хранилище пусто</b>\n\nСюда можно убирать карты, чтобы они не мешали в коллекции.",
            get_collection_menu()
        )
    
    text = "📦 <b>Твоё хранилище</b>\n\n"
    for i, (card, uc_id) in enumerate(rows, 1):
        text += f"{i}. 🃏 {card.name} (<code>{uc_id}</code>)\n"
    
    text += "\n<i>Введи номер карты, чтобы вернуть её в коллекцию:</i>"
    
    await state.set_state(StorageState.waiting_return)
    await state.update_data(storage_list=[uc_id for _, uc_id in rows])
    
    b = InlineKeyboardBuilder()
    b.button(text="🔙 Назад", callback_data=CardsMenu(action="menu_collection"))
    b.adjust(1)
    
    await safe_render(query, text, b.as_markup())


@router.message(StorageState.waiting_return, F.text)
async def handle_storage_return(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    storage_list = data.get("storage_list", [])
    await state.clear()
    
    try:
        index = int(message.text.strip()) - 1
        if index < 0 or index >= len(storage_list):
            raise ValueError
    except ValueError:
        return await message.answer("❌ Неверный номер карты")
    
    uc_id = storage_list[index]
    
    async with AsyncSessionLocal() as session:
        uc = await session.get(UserCard, uc_id)
        if not uc:
            return await message.answer("❌ Карта не найдена")
        
        user = (await session.execute(
            select(User).where(User.telegram_id == message.from_user.id)
        )).scalar_one_or_none()
        
        if not user or uc.user_id != user.id:
            return await message.answer("❌ Это не твоя карта")
        
        card = await session.get(Card, uc.card_id)
        card_name = card.name if card else "Карта"
        
        uc.in_storage = False
        uc.is_craft = True
        await session.commit()
    
    await message.answer(f"✅ Карта «{card_name}» возвращена в коллекцию!")


# ═════════════════════════════════════════════
# ПРОГРЕСС / ТИРАЖ / ТОП / ИНДЕКС
# ═════════════════════════════════════════════

@router.callback_query(CardsMenu.filter(F.action == "progress"))
async def cb_collection_progress(query: CallbackQuery, callback_data: CardsMenu) -> None:
    await safe_answer(query)
    page = callback_data.index or 0
    
    async with AsyncSessionLocal() as session:
        user = (await session.execute(
            select(User).where(User.telegram_id == query.from_user.id)
        )).scalar_one_or_none()
        
        if not user:
            return await safe_render(query, "❌ Сначала /start")

        all_cards = (await session.execute(
            select(Card).where(Card.is_active == True).order_by(Card.rarity, Card.name)
        )).scalars().all()
        
        user_cards = (await session.execute(
            select(UserCard.card_id).where(UserCard.user_id == user.id).distinct()
        )).scalars().all()
        
        owned_ids = set(user_cards)
        
        total_cards = len(all_cards)
        owned_count = sum(1 for c in all_cards if c.id in owned_ids)
        
        text = f"📊 <b>Прогресс коллекции</b>\n\n"
        percent = int(owned_count/total_cards*100) if total_cards > 0 else 0
        text += f"Собрано: <b>{owned_count}</b> из <b>{total_cards}</b> ({percent}%)\n\n"
        
        rarities = {}
        for c in all_cards:
            rarities.setdefault(c.rarity, []).append(c)
            
        for rarity, cards_in_rarity in rarities.items():
            owned_in_rarity = sum(1 for c in cards_in_rarity if c.id in owned_ids)
            emoji = RARITY_EMOJI.get(rarity, "⚪")
            text += f"{emoji} {RARITY_NAMES[rarity]}: <b>{owned_in_rarity}/{len(cards_in_rarity)}</b>\n"

        per_page = 10
        total_pages = max(1, (total_cards + per_page - 1) // per_page)
        page = max(0, min(page, total_pages - 1))
        
        chunk = all_cards[page * per_page:(page + 1) * per_page]
        
        text += f"\n<b>Страница {page + 1}/{total_pages}</b>\n\n"
        for c in chunk:
            mark = "✅" if c.id in owned_ids else "❌"
            emoji = RARITY_EMOJI.get(c.rarity, "⚪")
            text += f"{mark} {emoji} {c.name}\n"

    b = InlineKeyboardBuilder()
    if page > 0:
        b.button(text="⬅️", callback_data=CardsMenu(action="progress", index=page - 1).pack())
    b.button(text=f"{page + 1}/{total_pages}", callback_data="noop")
    if page < total_pages - 1:
        b.button(text="➡️", callback_data=CardsMenu(action="progress", index=page + 1).pack())
        
    b.button(text="🔙 Назад", callback_data=CardsMenu(action="menu_stats"))
    b.adjust(3, 1)
    
    await safe_render(query, text, b.as_markup())


@router.callback_query(CardsMenu.filter(F.action == "limited"))
async def cb_limited_cards(query: CallbackQuery) -> None:
    await safe_answer(query)
    
    async with AsyncSessionLocal() as session:
        cards = (await session.execute(
            select(Card)
            .where(Card.max_supply.is_not(None), Card.is_active == True)
            .order_by((Card.max_supply - Card.issued).asc())
        )).scalars().all()
        
    if not cards:
        return await safe_render(
            query,
            "📜 <b>Ограниченных тиражей пока нет</b>",
            get_stats_menu()
        )

    text = "📜 <b>Ограниченный тираж</b>\n\n"
    
    for c in cards:
        left = c.max_supply - c.issued
        emoji = RARITY_EMOJI.get(c.rarity, "⚪")
        status = f"осталось <b>{left}</b>" if left > 0 else "🚫 <b>распродано</b>"
        text += f"{emoji} <b>{c.name}</b>\n   {c.issued}/{c.max_supply} · {status}\n"

    b = InlineKeyboardBuilder()
    b.button(text="🔙 Назад", callback_data=CardsMenu(action="menu_stats"))
    b.adjust(1)
    
    await safe_render(query, text, b.as_markup())


@router.callback_query(CardsMenu.filter(F.action == "rarest"))
async def cb_rarest(query: CallbackQuery) -> None:
    await safe_answer(query)

    async with AsyncSessionLocal() as session:
        rarest = await get_rarest_cards(session, limit=10)

    if not rarest:
        await safe_render(query, "🏆 <b>Пока нет данных</b>", get_stats_menu())
        return

    medals = ["🥇", "🥈", "🥉", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣", "🔟"]

    text = "🏆 <b>Топ-10 редких карт</b>\n\n"
    for i, item in enumerate(rarest):
        card = item["card"]
        medal = medals[i] if i < len(medals) else f"{i + 1}."
        emoji = RARITY_EMOJI.get(card.rarity, "⚪")
        text += (
            f"{medal} {emoji} <b>{card.name}</b>\n"
            f"    👥 {item['owners']} владельцев · {item['percent']}%\n"
        )

    b = InlineKeyboardBuilder()
    b.button(text="🔙 Назад", callback_data=CardsMenu(action="menu_stats"))
    b.adjust(1)

    await safe_render(query, text, b.as_markup())


@router.callback_query(F.data.startswith("idx_"))
async def cb_index(query: CallbackQuery) -> None:
    await safe_answer(query)
    card_id = int(query.data.replace("idx_", ""))

    async with AsyncSessionLocal() as session:
        card = (await session.execute(
            select(Card).where(Card.id == card_id)
        )).scalar_one_or_none()

        if card is None:
            await safe_answer(query, "❌ Карта не найдена", show_alert=True)
            return

        changes = {}
        for label, hours in [("1 час", 1), ("6 часов", 6), ("24 часа", 24), ("7 дней", 168)]:
            changes[label] = await get_price_change(session, card.id, hours)

        ownership = await get_ownership(session, card.id)

    ownership_text = format_ownership(ownership)

    text = (
        f"📊 <b>{card.name}</b> — динамика\n\n"
        f"{ownership_text}\n\n"
    )
    for label, change in changes.items():
        text += f"<b>{label}:</b> {format_change(change)}\n"

    b = InlineKeyboardBuilder()
    b.button(text="🔙 Назад", callback_data=CardsMenu(action="my"))
    await safe_render(query, text, b.as_markup())


# ═════════════════════════════════════════════
# ТРЕЙД / ПРОДАЖА / ДРОП / СЛИЯНИЕ
# ═════════════════════════════════════════════

@router.callback_query(F.data.startswith("trd_"))
async def cb_trade_start(query: CallbackQuery, state: FSMContext) -> None:
    await safe_answer(query)
    user_card_id = int(query.data.replace("trd_", ""))
    await state.update_data(trade_uc_id=user_card_id)
    await state.set_state(TradeState.waiting_username)

    b = InlineKeyboardBuilder()
    b.button(text="🔙 Отмена", callback_data=CardsMenu(action="my"))
    await safe_render(
        query,
        "🎁 <b>Передача карты</b>\n\nВведи юз получателя (без @):",
        b.as_markup(),
    )


@router.message(TradeState.waiting_username)
async def cb_trade_confirm(message: Message, state: FSMContext) -> None:
    username = message.text.strip().lstrip("@").lower()
    data = await state.get_data()
    user_card_id = data.get("trade_uc_id")
    await state.clear()

    if not username:
        await message.answer("❌ Пустой юз")
        return

    async with AsyncSessionLocal() as session:
        sender = (await session.execute(
            select(User).where(User.telegram_id == message.from_user.id)
        )).scalar_one_or_none()

        receiver = (await session.execute(
            select(User).where(User.username_normalized == username)
        )).scalar_one_or_none()

        if sender is None:
            await message.answer("❌ Сначала /start")
            return
        if receiver is None:
            await message.answer("❌ Игрок не найден")
            return
        if sender.id == receiver.id:
            await message.answer("❌ Нельзя передать себе")
            return

        user_card = (await session.execute(
            select(UserCard).where(
                UserCard.id == user_card_id,
                UserCard.user_id == sender.id,
            )
        )).scalar_one_or_none()

        if user_card is None:
            await message.answer("❌ Карта не найдена")
            return

        card = (await session.execute(
            select(Card).where(Card.id == user_card.card_id)
        )).scalar_one_or_none()

        user_card.user_id = receiver.id
        user_card.acquired_at = datetime.utcnow()
        await session.commit()

        card_name = card.name
        receiver_tg = receiver.telegram_id
        sender_name = sender.username

    await message.answer(
        f"✅ <b>Карта передана!</b>\n\nКому: @{username}\nКарта: {card_name}",
        parse_mode="HTML",
    )

    try:
        await message.bot.send_message(
            receiver_tg,
            f"🎁 <b>Ты получил карту!</b>\n\nОт: @{sender_name}\nКарта: {card_name}",
            parse_mode="HTML",
        )
    except Exception:
        pass


@router.callback_query(F.data.startswith("sll_"))
async def cb_sell(query: CallbackQuery) -> None:
    await safe_answer(query)
    user_card_id = int(query.data.replace("sll_", ""))
    result_text = None

    async with AsyncSessionLocal() as session:
        user = (await session.execute(
            select(User).where(User.telegram_id == query.from_user.id)
        )).scalar_one_or_none()

        if user is None:
            await query.bot.send_message(query.from_user.id, "❌ Сначала /start")
            return

        user_card = (await session.execute(
            select(UserCard).where(
                UserCard.id == user_card_id,
                UserCard.user_id == user.id,
            )
        )).scalar_one_or_none()

        if user_card is None:
            await query.bot.send_message(query.from_user.id, "❌ Карта не найдена")
            return

        card = (await session.execute(
            select(Card).where(Card.id == user_card.card_id)
        )).scalar_one_or_none()

        if card is None:
            await query.bot.send_message(query.from_user.id, "❌ Карта не найдена")
            return
            
        if not card.is_sellable:
            await query.bot.send_message(query.from_user.id, "⛔ Эту карту нельзя продать (эксклюзив)")
            return

        price = int(card.current_price * (1 - MARKET_FEE))
        user.balance += price
        await session.delete(user_card)
        await session.commit()

        card_name = card.name
        new_balance = user.balance
        result_text = (
            f"💰 <b>Продано!</b>\n\n"
            f"🃏 {card_name}\n"
            f"💵 +{price:,} монет\n"
            f"💰 Баланс: {new_balance:,}"
        )
        user_id = user.id

    try:
        await query.bot.send_message(query.from_user.id, result_text, parse_mode="HTML")
    except Exception:
        pass

    await cb_my(query)


@router.callback_query(F.data.startswith("sllall_"))
async def cb_sell_all(query: CallbackQuery) -> None:
    await safe_answer(query)

    parts = query.data.replace("sllall_", "").split("_")
    try:
        card_id = int(parts[0])
        rarity = parts[1] if len(parts) > 1 else "all"
    except (ValueError, IndexError):
        await query.bot.send_message(query.from_user.id, "❌ Ошибка")
        return

    result_text = None

    async with AsyncSessionLocal() as session:
        user = (await session.execute(
            select(User).where(User.telegram_id == query.from_user.id)
        )).scalar_one_or_none()

        if user is None:
            await query.bot.send_message(query.from_user.id, "❌ Сначала /start")
            return

        card = (await session.execute(
            select(Card).where(Card.id == card_id)
        )).scalar_one_or_none()

        if card is None:
            await query.bot.send_message(query.from_user.id, "❌ Карта не найдена")
            return
            
        if not card.is_sellable:
            await query.bot.send_message(query.from_user.id, "⛔ Эту карту нельзя продать")
            return

        user_cards = (await session.execute(
            select(UserCard).where(
                UserCard.user_id == user.id,
                UserCard.card_id == card_id,
            )
        )).scalars().all()

        if not user_cards:
            await query.bot.send_message(query.from_user.id, "❌ Нет таких карт")
            return

        count = len(user_cards)
        total = 0
        for uc in user_cards:
            price = int(card.current_price * (1 - MARKET_FEE))
            total += price
            await session.delete(uc)

        user.balance += total
        await session.commit()

        card_name = card.name
        new_balance = user.balance
        result_text = (
            f"💰 <b>Продано {count}×</b>\n\n"
            f"🃏 {card_name}\n"
            f"💵 +{total:,} монет\n"
            f"💰 Баланс: {new_balance:,}"
        )
        user_id = user.id

    try:
        await query.bot.send_message(query.from_user.id, result_text, parse_mode="HTML")
    except Exception:
        pass

    await cb_my(query)


@router.callback_query(CardsMenu.filter(F.action == "drop"))
async def cb_drop(query: CallbackQuery) -> None:
    await safe_answer(query)

    async with AsyncSessionLocal() as session:
        user = (await session.execute(
            select(User).where(User.telegram_id == query.from_user.id)
        )).scalar_one_or_none()

        if user is None:
            await safe_render(query, "❌ Сначала /start")
            return

        if user.daily_attempts <= 0:
            now = datetime.utcnow()
            tomorrow = datetime(now.year, now.month, now.day) + timedelta(days=1)
            diff = tomorrow - now
            hours = diff.seconds // 3600
            minutes = (diff.seconds % 3600) // 60

            await safe_render(
                query,
                f"🎴 <b>Попытки закончились</b>\n\n"
                f"⏳ Следующие через: <b>{hours}ч {minutes}м</b>\n\n"
                f"Или купи в 🛒 Магазине.",
                get_drop_menu(),
            )
            return

        clan, _ = await get_user_clan(session, user.id)
        bonuses = get_clan_bonuses(clan.level, clan) if clan else None

        drop_bonus = bonuses.drop_bonus if bonuses else 0.0
        
        card, is_iw, is_cursed = await Drop.drop_card_with_bonus(session, drop_bonus)

        if card is None:
            await safe_render(query, "❌ Нет карт в базе", get_drop_menu())
            return

        serial = None
        if card.max_supply is not None:
            serial = card.issued

        session.add(UserCard(
            user_id=user.id,
            card_id=card.id,
            is_iw=is_iw,
            is_cursed=is_cursed,
            acquired_price=card.current_price,
            serial_number=serial,
        ))
        user.daily_attempts -= 1
        user.snowflakes += 10

        money_bonus = bonuses.money_bonus if bonuses else 0.0
        bonus_money = 0
        if money_bonus > 0:
            base_reward = 10
            bonus_money = int(base_reward * (1 + money_bonus))
            user.balance += bonus_money

        await session.commit()

        await award_clan_score(session, user.id, "drop", 1)

        ownership = await get_ownership(session, card.id)

        remaining = user.daily_attempts
        card_issued = card.issued
        card_max_supply = card.max_supply
        card_name = card.name
        card_rarity = card.rarity
        card_price = card.current_price
        card_image = card.image_file_id

    emoji = RARITY_EMOJI.get(card_rarity, "⚪")
    iw_text = " ⭐ <b>INDY WINNER!</b>" if is_iw else ""
    cursed_text = " 👻 <b>ПРОКЛЯТАЯ!</b>" if is_cursed else ""
    limit_text = ""
    if card_max_supply is not None:
        limit_text = f"\n📜 Тираж: <b>{card_issued}/{card_max_supply}</b>"
        if serial is not None:
            limit_text += f"\n🔢 Твой номер: <b>#{serial}</b>"

    ownership_text = format_ownership(ownership)

    bonus_line = ""
    if bonuses and (bonuses.drop_bonus > 0 or bonus_money > 0):
        bonus_line = (
            f"\n\n🏰 <b>Бонус клана:</b>\n"
            f"🍀 Дроп: +{bonuses.drop_bonus * 100:.0f}%\n"
            f"💰 Монеты: +{bonus_money}"
        )

    text = (
        f"🎴 <b>Дроп!</b>\n\n"
        f"{emoji} <b>{card_name}</b>{iw_text}{cursed_text}\n"
        f"Редкость: {RARITY_NAMES[card_rarity]}\n"
        f"Цена: {card_price:,}{limit_text}\n"
        f"{ownership_text}"
        f"{bonus_line}\n\n"
        f"❄️ +10 снежинок\n"
        f"Осталось: <b>{remaining}</b>"
    )

    b = InlineKeyboardBuilder()
    b.button(text="🎴 Ещё раз", callback_data=CardsMenu(action="drop"))
    b.button(text="🎴 Ещё раз ×10", callback_data=CardsMenu(action="drop10"))
    b.button(text="🔙 В меню дропа", callback_data=CardsMenu(action="menu_drop"))
    b.adjust(2, 1)

    await safe_render(query, text, b.as_markup(), photo_file_id=card_image)


@router.callback_query(CardsMenu.filter(F.action == "drop10"))
async def cb_drop_10(query: CallbackQuery) -> None:
    await safe_answer(query)

    async with AsyncSessionLocal() as session:
        user = (await session.execute(
            select(User).where(User.telegram_id == query.from_user.id)
        )).scalar_one_or_none()

        if user is None:
            return await safe_render(query, "❌ Сначала /start")

        if user.daily_attempts < 10:
            return await safe_render(
                query, 
                f"❌ Нужно 10 попыток. У тебя {user.daily_attempts}.", 
                get_drop_menu()
            )

        clan, _ = await get_user_clan(session, user.id)
        bonuses = get_clan_bonuses(clan.level, clan) if clan else None
        drop_bonus = bonuses.drop_bonus if bonuses else 0.0

        results = []
        total_value = 0
        
        for _ in range(10):
            card, is_iw, is_cursed = await Drop.drop_card_with_bonus(session, drop_bonus)
            if card:
                serial = card.issued if card.max_supply is not None else None
                session.add(UserCard(
                    user_id=user.id, 
                    card_id=card.id, 
                    is_iw=is_iw, 
                    is_cursed=is_cursed, 
                    acquired_price=card.current_price,
                    serial_number=serial,
                ))
                results.append((card, is_iw, is_cursed))
                total_value += card.current_price

        user.daily_attempts -= 10
        user.snowflakes += 100
        await session.commit()

        await award_clan_score(session, user.id, "drop", 10)

        remaining = user.daily_attempts

        text = f"🎴 <b>Массовый дроп (10 карт)</b>\n\n"
        text += f"💰 Общая стоимость: <b>{total_value:,}</b>\n"
        text += f"❄️ +100 снежинок\n"
        text += f"🎴 Осталось попыток: <b>{remaining}</b>\n\n"
        
        for i, (card, is_iw, is_cursed) in enumerate(results, 1):
            emoji = RARITY_EMOJI.get(card.rarity, "⚪")
            iw = " ⭐" if is_iw else ""
            cursed = " 👻" if is_cursed else ""
            text += f"{i}. {emoji} {card.name}{iw}{cursed}\n"

    b = InlineKeyboardBuilder()
    b.button(text="🎴 Ещё раз ×10", callback_data=CardsMenu(action="drop10"))
    b.button(text="🔙 В меню дропа", callback_data=CardsMenu(action="menu_drop"))
    b.adjust(2)

    await safe_render(query, text, b.as_markup())


@router.callback_query(CardsMenu.filter(F.action == "merge"))
async def cb_merge_menu(query: CallbackQuery) -> None:
    await safe_answer(query)
    await safe_render(
        query,
        "🔀 <b>Слияние карт</b>\n\n3 карты → 1 новая\nШанс: <b>70%</b>\nLegendary → Limited: <b>20%</b>",
        get_merge_menu(),
    )


@router.callback_query(F.data.startswith("mg_"))
async def cb_merge(query: CallbackQuery) -> None:
    await safe_answer(query)
    rarity = query.data.replace("mg_", "")

    async with AsyncSessionLocal() as session:
        user = (await session.execute(
            select(User).where(User.telegram_id == query.from_user.id)
        )).scalar_one_or_none()

        if user is None:
            return

        result = await merge_cards(session, user.id, rarity, snowflakes_reward=20)

    if not result.ok:
        await safe_answer(query, result.reason, show_alert=True)
        return

    if result.result == "burn":
        await safe_render(query, "❌ <b>Фейл!</b>\n\nКарты сгорели.\n\n❄️ +20 снежинок", get_merge_menu())
    else:
        await safe_render(
            query,
            f"✅ <b>Успех!</b>\n\nПолучена: {RARITY_NAMES[result.result]}\n{result.card_name}\n\n❄️ +20 снежинок",
            get_merge_menu(),
        )


@router.callback_query(F.data == "noop")
async def cb_noop(query: CallbackQuery) -> None:
    await safe_answer(query)
