"""Админ-команды для управления зимним магазином."""

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message
from sqlalchemy import select

from backend.bot.utils.decorators import check_role
from backend.core.logger import setup_logger
from backend.db.models import WinterShopItem, Card
from backend.db.session import AsyncSessionLocal

router = Router()
logger = setup_logger()


class WinterAdminState(StatesGroup):
    waiting_name = State()
    waiting_description = State()
    waiting_price = State()
    waiting_icon = State()
    waiting_card_id = State()


@router.message(Command("winter_add"))
async def cmd_winter_add(message: Message, state: FSMContext) -> None:
    if not await check_role(message.from_user.id, "admin"):
        return

    await state.set_state(WinterAdminState.waiting_name)
    await message.answer(
        "🎄 <b>Добавление товара в зимний магазин</b>\n\n"
        "Шаг 1/5: Введи название товара.",
        parse_mode="HTML",
    )


@router.message(WinterAdminState.waiting_name)
async def handle_name(message: Message, state: FSMContext) -> None:
    name = message.text.strip()[:64]
    if len(name) < 2:
        return await message.answer("❌ Минимум 2 символа")

    await state.update_data(name=name)
    await state.set_state(WinterAdminState.waiting_description)
    await message.answer("Шаг 2/5: Введи описание (или «-» чтобы пропустить).")


@router.message(WinterAdminState.waiting_description)
async def handle_description(message: Message, state: FSMContext) -> None:
    desc = message.text.strip()
    if desc == "-":
        desc = None
    else:
        desc = desc[:256]

    await state.update_data(description=desc)
    await state.set_state(WinterAdminState.waiting_price)
    await message.answer("Шаг 3/5: Введи цену в снежинках (целое число).")


@router.message(WinterAdminState.waiting_price)
async def handle_price(message: Message, state: FSMContext) -> None:
    try:
        price = int(message.text.strip())
        if price <= 0:
            raise ValueError
    except ValueError:
        return await message.answer("❌ Цена должна быть положительным числом")

    await state.update_data(price=price)
    await state.set_state(WinterAdminState.waiting_icon)
    await message.answer(
        "Шаг 4/5: Введи иконку (например, <code>lucide:snowflake</code>, <code>lucide:gift</code>, <code>lucide:star</code>).",
        parse_mode="HTML",
    )


@router.message(WinterAdminState.waiting_icon)
async def handle_icon(message: Message, state: FSMContext) -> None:
    icon = message.text.strip()[:32]
    if len(icon) < 2:
        return await message.answer("❌ Иконка слишком короткая")

    await state.update_data(icon=icon)
    await state.set_state(WinterAdminState.waiting_card_id)
    await message.answer(
        "Шаг 5/5: Введи ID карты (или <code>0</code>, если товар без карты).",
        parse_mode="HTML",
    )


@router.message(WinterAdminState.waiting_card_id)
async def handle_card_id(message: Message, state: FSMContext) -> None:
    try:
        card_id = int(message.text.strip())
        if card_id < 0:
            raise ValueError
    except ValueError:
        return await message.answer("❌ ID должен быть целым числом (или 0)")

    data = await state.get_data()
    await state.clear()

    async with AsyncSessionLocal() as session:
        if card_id > 0:
            card = await session.get(Card, card_id)
            if card is None:
                return await message.answer(f"❌ Карта #{card_id} не найдена")

        item = WinterShopItem(
            name=data["name"],
            description=data["description"],
            price=data["price"],
            icon=data["icon"],
            card_id=card_id if card_id > 0 else None,
            is_active=True,
        )
        session.add(item)
        await session.commit()

    await message.answer(
        f"✅ <b>Товар добавлен!</b>\n\n"
        f"🎁 {data['name']}\n"
        f"💎 {data['price']} снежинок\n"
        f"🎨 {data['icon']}",
        parse_mode="HTML",
    )


@router.message(Command("winter_list"))
async def cmd_winter_list(message: Message) -> None:
    if not await check_role(message.from_user.id, "admin"):
        return

    async with AsyncSessionLocal() as session:
        items = (await session.execute(
            select(WinterShopItem).order_by(WinterShopItem.id)
        )).scalars().all()

    if not items:
        return await message.answer("📭 Зимний магазин пуст")

    text = "🎄 <b>Товары в зимнем магазине</b>\n\n"
    for item in items:
        status = "✅" if item.is_active else "🚫"
        text += (
            f"{status} <b>#{item.id}</b> {item.name}\n"
            f"   💎 {item.price} · {item.icon}\n"
            f"   🃏 {item.card_id or '—'}\n\n"
        )

    await message.answer(text, parse_mode="HTML")


@router.message(Command("winter_remove"))
async def cmd_winter_remove(message: Message) -> None:
    if not await check_role(message.from_user.id, "admin"):
        return

    parts = message.text.split()
    if len(parts) < 2:
        return await message.answer("Формат: <code>/winter_remove ID</code>", parse_mode="HTML")

    try:
        item_id = int(parts[1])
    except ValueError:
        return await message.answer("❌ ID должен быть числом")

    async with AsyncSessionLocal() as session:
        item = await session.get(WinterShopItem, item_id)
        if item is None:
            return await message.answer(f"❌ Товар #{item_id} не найден")

        await session.delete(item)
        await session.commit()

    await message.answer(f"✅ Товар #{item_id} удален")


@router.message(Command("winter_toggle"))
async def cmd_winter_toggle(message: Message) -> None:
    if not await check_role(message.from_user.id, "admin"):
        return

    parts = message.text.split()
    if len(parts) < 2:
        return await message.answer("Формат: <code>/winter_toggle ID</code>", parse_mode="HTML")

    try:
        item_id = int(parts[1])
    except ValueError:
        return await message.answer("❌ ID должен быть числом")

    async with AsyncSessionLocal() as session:
        item = await session.get(WinterShopItem, item_id)
        if item is None:
            return await message.answer(f"❌ Товар #{item_id} не найден")

        item.is_active = not item.is_active
        await session.commit()
        status = "включен" if item.is_active else "выключен"

    await message.answer(f"✅ Товар #{item_id} {status}")
