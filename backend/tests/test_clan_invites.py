import os
from datetime import datetime, timedelta
from types import SimpleNamespace

import pytest

os.environ.setdefault("BOT_TOKEN", "123456789:ABCDEFGHIJKLMNOPQRSTUVWXYZABCDEFGHI")
os.environ.setdefault("WEBHOOK_SECRET", "test-secret")
os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://user:password@localhost:5432/test")

from backend.bot.handlers import clan as clan_module
from backend.bot.keyboards.clan import (
    ClanMenu,
    get_clan_menu,
    get_invites_menu,
    get_no_clan_menu,
)
from backend.db.models import Clan, ClanInvite, User
from backend.services.clan import ClanResult, has_pending_invites


def _actions(markup) -> list[str]:
    return [
        ClanMenu.unpack(button.callback_data).action
        for row in markup.inline_keyboard
        for button in row
        if button.callback_data.startswith("clan:")
    ]


def test_invites_menu_has_accept_and_decline_buttons() -> None:
    markup = get_invites_menu([42])

    assert _actions(markup) == ["accept_invite", "decline_invite", "menu"]
    assert markup.inline_keyboard[0][0].callback_data == ClanMenu(
        action="accept_invite",
        invite_id=42,
    ).pack()
    assert markup.inline_keyboard[0][1].callback_data == ClanMenu(
        action="decline_invite",
        invite_id=42,
    ).pack()


def test_clan_menus_show_invites_notifications_only_when_needed() -> None:
    assert "invites" in _actions(get_no_clan_menu(has_incoming_invites=True))
    assert "invites" in _actions(get_clan_menu("member", has_incoming_invites=True))
    assert "invites" not in _actions(get_no_clan_menu())
    assert "invites" not in _actions(get_clan_menu("member"))


@pytest.mark.asyncio
async def test_invites_screen_renders_pending_invitation(
    test_db,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async with test_db() as session:
        inviter = User(
            id=1,
            telegram_id=101,
            username="leader",
            username_normalized="leader",
        )
        recipient = User(
            id=2,
            telegram_id=202,
            username="recipient",
            username_normalized="recipient",
        )
        clan = Clan(
            id=1,
            name="Speed Team",
            tag="SPD",
            owner_id=inviter.id,
        )
        session.add_all([inviter, recipient, clan])
        await session.flush()
        session.add(ClanInvite(
            id=1,
            clan_id=clan.id,
            from_user_id=inviter.id,
            to_user_id=recipient.id,
            status="pending",
            expires_at=datetime.utcnow() + timedelta(hours=1),
        ))
        await session.commit()
        assert await has_pending_invites(session, recipient.id)
        assert not await has_pending_invites(session, inviter.id)

    monkeypatch.setattr(clan_module, "AsyncSessionLocal", test_db)

    async def answer(*args, **kwargs) -> None:
        return None

    rendered = {}

    async def render(query, text, markup=None, photo_file_id=None) -> None:
        rendered["text"] = text
        rendered["markup"] = markup

    monkeypatch.setattr(clan_module, "safe_answer", answer)
    monkeypatch.setattr(clan_module, "safe_render", render)

    await clan_module.cb_invites(
        SimpleNamespace(from_user=SimpleNamespace(id=recipient.telegram_id)),
        SimpleNamespace(),
    )

    assert "Speed Team" in rendered["text"]
    assert "@leader" in rendered["text"]
    assert _actions(rendered["markup"]) == ["accept_invite", "decline_invite", "menu"]


@pytest.mark.asyncio
async def test_accept_invite_handler_opens_clan(
    test_db,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async with test_db() as session:
        user = User(
            id=1,
            telegram_id=101,
            username="recipient",
            username_normalized="recipient",
        )
        clan = Clan(
            id=1,
            name="Speed Team",
            tag="SPD",
            owner_id=user.id,
        )
        session.add_all([user, clan])
        await session.commit()

    monkeypatch.setattr(clan_module, "AsyncSessionLocal", test_db)

    async def accept(session, actor, invite_id: int) -> ClanResult:
        assert invite_id == 7
        return ClanResult(ok=True, clan_id=clan.id)

    answers = []
    rendered = {}

    async def answer(query, text=None, show_alert=False) -> None:
        answers.append(text)

    async def render(query, text, markup=None, photo_file_id=None) -> None:
        rendered["text"] = text
        rendered["markup"] = markup

    monkeypatch.setattr(clan_module, "accept_invite", accept)
    monkeypatch.setattr(clan_module, "safe_answer", answer)
    monkeypatch.setattr(clan_module, "safe_render", render)

    await clan_module.cb_accept_invite(
        SimpleNamespace(from_user=SimpleNamespace(id=user.telegram_id)),
        ClanMenu(action="accept_invite", invite_id=7),
    )

    assert answers == ["✅ Приглашение принято"]
    assert "Speed Team" in rendered["text"]


@pytest.mark.asyncio
async def test_decline_invite_handler_refreshes_invites(
    test_db,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async with test_db() as session:
        user = User(
            id=1,
            telegram_id=101,
            username="recipient",
            username_normalized="recipient",
        )
        session.add(user)
        await session.commit()

    monkeypatch.setattr(clan_module, "AsyncSessionLocal", test_db)

    async def decline(session, actor, invite_id: int) -> ClanResult:
        assert invite_id == 7
        return ClanResult(ok=True, clan_id=1)

    refreshed = []

    async def answer(*args, **kwargs) -> None:
        return None

    async def invites(query, state) -> None:
        refreshed.append(True)

    monkeypatch.setattr(clan_module, "decline_invite", decline)
    monkeypatch.setattr(clan_module, "safe_answer", answer)
    monkeypatch.setattr(clan_module, "cb_invites", invites)

    await clan_module.cb_decline_invite(
        SimpleNamespace(from_user=SimpleNamespace(id=user.telegram_id)),
        ClanMenu(action="decline_invite", invite_id=7),
        SimpleNamespace(),
    )

    assert refreshed == [True]
