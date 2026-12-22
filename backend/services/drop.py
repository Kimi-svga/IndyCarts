"""Дроп карт с учётом редкости, веса, лимита тиража и кланового бонуса."""

import random
from datetime import date, datetime, timedelta, timezone
from typing import Optional, Tuple

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.constants import DROP_CHANCES, IW_CHANCE
from backend.core.logger import setup_logger
from backend.db.models import Card

logger = setup_logger()


class Drop:
    @staticmethod
    def roll_rarity(drop_bonus: float = 0.0, night_bonus: bool = False) -> str:
        """
        Выбирает редкость по весам.
        
        Бонус клана — это МНОЖИТЕЛЬ для редких редкостей, а не перекладывание веса.
        Это гарантирует, что шанс обычных карт (Basic, Rare, Epic) не падает.
        """
        weights = dict(DROP_CHANCES)

        # Ночной бафф: Legendary ×1.5
        if night_bonus:
            weights["legendary"] = weights.get("legendary", 0) * 1.5

        # Клановый бонус: умножаем вес редких редкостей
        if drop_bonus > 0:
            for r in ("legendary", "limited", "season"):
                if r in weights:
                    weights[r] *= (1 + drop_bonus)

        # Убираем нулевые веса
        items = [(r, w) for r, w in weights.items() if w > 0]
        if not items:
            return "basic"

        rarities, chances = zip(*items)
        return random.choices(rarities, weights=chances, k=1)[0]

    @staticmethod
    def roll_iw() -> bool:
        return random.randint(1, 100) <= IW_CHANCE

    @staticmethod
    def is_halloween() -> bool:
        today = date.today()
        if today.month == 10 and today.day in (29, 30, 31):
            return True
        if today.month == 11 and today.day in (1, 2):
            return True
        return False

    @staticmethod
    def is_night() -> bool:
        # МСК = UTC+3
        now = datetime.now(timezone.utc) + timedelta(hours=3)
        return 0 <= now.hour < 6

    @staticmethod
    async def get_random_card(session: AsyncSession, rarity: str) -> Optional[Card]:
        """
        Честная взвешенная выборка внутри редкости.
        
        ВАЖНО: мы не блокируем ВСЕ карты (это вызывает дедлоки).
        Мы выбираем карту, а потом блокируем ТОЛЬКО её.
        """
        # 1. Берем все карты без блокировки
        stmt = (
            select(Card.id, Card.drop_weight)
            .where(
                Card.rarity == rarity,
                Card.is_active == True,
                Card.in_drop == True,
                (Card.max_supply == None) | (Card.issued < Card.max_supply),
            )
        )
        rows = (await session.execute(stmt)).all()
        if not rows:
            return None

        # 2. Фильтруем нулевые веса (чтобы карта с drop_weight=0 никогда не выпадала)
        valid_rows = [r for r in rows if (r.drop_weight or 0) > 0]
        if not valid_rows:
            return None

        # 3. Выбираем карту по весам
        ids = [r.id for r in valid_rows]
        weights = [float(r.drop_weight) for r in valid_rows]
        chosen_id = random.choices(ids, weights=weights, k=1)[0]

        # 4. Блокируем ТОЛЬКО выбранную карту
        card = (await session.execute(
            select(Card).where(Card.id == chosen_id).with_for_update()
        )).scalar_one_or_none()

        if card is None:
            return None

        # 5. Проверяем тираж ещё раз (пока ждали блокировку, кто-то мог забрать последнюю)
        if card.max_supply is not None:
            if card.issued >= card.max_supply:
                return None  # Тираж кончился, пока ждали
            card.issued += 1
            await session.flush()

        return card

    @staticmethod
    async def drop_card_with_bonus(
        session: AsyncSession, drop_bonus: float = 0.0
    ) -> Tuple[Optional[Card], bool, bool]:
        night = Drop.is_night()

        # Пробуем до 3 раз: если в выпавшей редкости нет карт — переролливаем
        card = None
        for _ in range(3):
            rarity = Drop.roll_rarity(drop_bonus, night_bonus=night)
            card = await Drop.get_random_card(session, rarity)
            if card is not None:
                break

        if card is None:
            logger.warning("Дроп: не удалось найти карту после рероллов")
            return None, False, False

        is_iw = Drop.roll_iw()

        is_cursed = False
        if Drop.is_halloween() and random.random() < 0.15:
            is_cursed = True
            logger.info(f"👻 Выпала проклятая карта: {card.name}")

        return card, is_iw, is_cursed
