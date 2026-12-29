from types import SimpleNamespace

import pytest
from aiogram.exceptions import TelegramBadRequest
from aiogram.methods import AnswerCallbackQuery

from backend.bot.utils.stable import safe_render


def _telegram_error(message: str) -> TelegramBadRequest:
    return TelegramBadRequest(
        method=AnswerCallbackQuery(callback_query_id="1"),
        message=message,
    )


class FakeMessage:
    def __init__(
        self,
        *,
        photo: bool = False,
        edit_error: Exception | None = None,
        send_error: Exception | None = None,
    ) -> None:
        self.photo = [object()] if photo else None
        self.edit_error = edit_error
        self.send_error = send_error
        self.calls: list[tuple] = []

    async def _edit(self, name: str, **kwargs) -> None:
        self.calls.append((name, kwargs))
        if self.edit_error:
            raise self.edit_error

    async def edit_text(self, **kwargs) -> None:
        await self._edit("edit_text", **kwargs)

    async def edit_media(self, **kwargs) -> None:
        await self._edit("edit_media", **kwargs)

    async def edit_caption(self, **kwargs) -> None:
        await self._edit("edit_caption", **kwargs)

    async def answer(self, text: str, **kwargs) -> None:
        self.calls.append(("answer", text, kwargs))
        if self.send_error:
            raise self.send_error

    async def answer_photo(self, photo: str, **kwargs) -> None:
        self.calls.append(("answer_photo", photo, kwargs))
        if self.send_error:
            raise self.send_error

    async def delete(self) -> None:
        self.calls.append(("delete",))


@pytest.mark.asyncio
async def test_photo_to_text_uses_caption_edit() -> None:
    message = FakeMessage(photo=True)

    await safe_render(SimpleNamespace(message=message), "new text")

    assert [call[0] for call in message.calls] == ["edit_caption"]


@pytest.mark.asyncio
async def test_text_to_photo_sends_before_deleting_old_message() -> None:
    message = FakeMessage()

    await safe_render(SimpleNamespace(message=message), "new photo", photo_file_id="photo-id")

    assert [call[0] for call in message.calls] == ["answer_photo", "delete"]


@pytest.mark.asyncio
async def test_not_modified_does_not_replace_message() -> None:
    message = FakeMessage(
        edit_error=_telegram_error("message is not modified"),
    )

    await safe_render(SimpleNamespace(message=message), "same text")

    assert [call[0] for call in message.calls] == ["edit_text"]


@pytest.mark.asyncio
async def test_failed_fallback_send_keeps_old_message() -> None:
    message = FakeMessage(
        edit_error=_telegram_error("cannot edit"),
        send_error=RuntimeError("send failed"),
    )

    await safe_render(SimpleNamespace(message=message), "new text")

    assert [call[0] for call in message.calls] == ["edit_text", "answer"]
