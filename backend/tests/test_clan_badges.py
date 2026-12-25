from datetime import datetime, timedelta

from sqlalchemy import create_engine, inspect, text

from backend.db.models import Clan, User
from backend.db.session import _ensure_clan_badge_column
from backend.services.clan import can_use_clan_badge


def test_only_owner_with_active_indy_plus_can_use_badge():
    now = datetime.now()
    owner = User(id=1, plus_tier="indy_plus", plus_expires_at=now + timedelta(days=1))
    clan = Clan(id=1, owner_id=owner.id)

    assert can_use_clan_badge(clan, owner)
    other_user = User(
        id=2,
        plus_tier="indy_plus",
        plus_expires_at=now + timedelta(days=1),
    )
    expired_owner = User(
        id=1,
        plus_tier="indy_plus",
        plus_expires_at=now - timedelta(days=1),
    )
    assert not can_use_clan_badge(clan, other_user)
    assert not can_use_clan_badge(clan, expired_owner)


def test_clan_badge_migration_adds_column_to_existing_sqlite_table():
    engine = create_engine("sqlite:///:memory:")
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE clans (id INTEGER PRIMARY KEY)"))
        _ensure_clan_badge_column(connection)
        columns = {column["name"] for column in inspect(connection).get_columns("clans")}

    assert "badge" in columns
    engine.dispose()
