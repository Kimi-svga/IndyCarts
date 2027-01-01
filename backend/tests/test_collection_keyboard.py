from types import SimpleNamespace

import pytest

from backend.bot.handlers.cards import COLLECTION_ROW_SIZE, _collection_strip
from backend.bot.keyboards.cards import get_collection_menu, get_filter_menu


def make_rows(count: int) -> list:
    return [
        (
            SimpleNamespace(
                id=index + 1,
                name=f"Card {index + 1}",
                rarity="rare",
                max_supply=None,
                issued=0,
                team=None,
                current_price=100,
                image_file_id=None,
            ),
            1,
            index + 1,
        )
        for index in range(count)
    ]


def button_texts(markup) -> list[str]:
    return [
        button.text
        for row in markup.inline_keyboard
        for button in row
    ]


def test_collection_strip_keeps_five_card_buttons_in_one_row():
    markup = _collection_strip(make_rows(12), 6, "all||0")

    assert len(markup.inline_keyboard) == 1
    row = markup.inline_keyboard[0]
    assert len(row) == COLLECTION_ROW_SIZE
    assert [button.callback_data for button in row] == [
        f"nav_{index}|all||0" for index in range(4, 9)
    ]
    assert row[2].text.startswith("▶")


def test_collection_strip_stays_inside_collection_at_the_end():
    markup = _collection_strip(make_rows(12), 11, "all||0")

    row = markup.inline_keyboard[0]
    assert [button.callback_data for button in row] == [
        f"nav_{index}|all||0" for index in range(7, 12)
    ]
    assert row[-1].text.startswith("▶")


def test_collection_strip_handles_small_collections():
    markup = _collection_strip(make_rows(3), 1, "all||0")

    assert len(markup.inline_keyboard[0]) == 3


def test_filter_and_collection_buttons_use_compact_emoji_labels():
    filter_markup = get_filter_menu(["Alpha", "Beta"])
    filter_texts = button_texts(filter_markup)
    collection_texts = button_texts(get_collection_menu())

    assert [len(row) for row in filter_markup.inline_keyboard] == [3, 3, 1, 2, 3]
    assert "📊×2" in filter_texts
    assert "🔄" in filter_texts
    assert "🔙" in filter_texts
    assert "🟡" in filter_texts
    assert "🟡 Legendary" not in filter_texts
    assert "📊 Только дубли" not in filter_texts
    assert "🃏 Коллекция" in collection_texts
    assert "🔙" in collection_texts


@pytest.mark.asyncio
async def test_show_card_builds_fixed_rows_with_compact_actions(monkeypatch):
    from backend.bot.handlers import cards as cards_handler

    rows = make_rows(6)
    rows[3] = (rows[3][0], 2, rows[3][2])
    captured = {}

    class FakeSession:
        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, traceback):
            return None

        async def get(self, model, item_id):
            return SimpleNamespace(is_craft=True, in_storage=False)

    async def fake_price_change(session, card_id, hours):
        return 0

    async def fake_ownership(session, card_id):
        return {}

    async def fake_render(query, text, markup, **kwargs):
        captured["markup"] = markup

    monkeypatch.setattr(cards_handler, "AsyncSessionLocal", lambda: FakeSession())
    monkeypatch.setattr(cards_handler, "get_price_change", fake_price_change)
    monkeypatch.setattr(cards_handler, "get_ownership", fake_ownership)
    monkeypatch.setattr(cards_handler, "format_change", lambda value: "")
    monkeypatch.setattr(cards_handler, "format_ownership", lambda value: "")
    monkeypatch.setattr(cards_handler, "safe_render", fake_render)

    await cards_handler.show_card(None, rows, 3, "all")

    markup = captured["markup"]
    assert [len(row) for row in markup.inline_keyboard] == [5, 5, 4, 3]
    texts = button_texts(markup)
    assert "💰1" in texts
    assert "💰×2" in texts
    assert "📊" in texts
    assert "🎁" in texts
    assert "⚙️" in texts
    assert "📦" in texts
    assert "🔙" in texts
