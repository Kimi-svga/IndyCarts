"""registry background tasks."""

import asyncio
from backend.core.logger import setup_logger

logger = setup_logger()


class BackgroundTaskRegistry:
    """Отслеживает фоновые задачи и жёстко отменяет их при shutdown."""

    def __init__(self) -> None:
        self._tasks: set[asyncio.Task] = set()

    def spawn(self, coro, name: str = "task") -> asyncio.Task:
        task = asyncio.create_task(coro, name=name)
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)
        return task

    async def shutdown(self, timeout: float = 5.0) -> None:
        if not self._tasks:
            logger.info("📭 Нет активных задач")
            return

        logger.info(f"🛑 Отмена {len(self._tasks)} задач...")
        for task in self._tasks:
            task.cancel()

        done, pending = await asyncio.wait(
            self._tasks,
            timeout=timeout,
            return_when=asyncio.ALL_COMPLETED,
        )

        if pending:
            logger.warning(f"⚠️ Не завершились: {len(pending)}")
        else:
            logger.info(f"✅ Отменено: {len(done)}")
