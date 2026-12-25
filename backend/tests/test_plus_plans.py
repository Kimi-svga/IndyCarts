from datetime import datetime, timedelta

from backend.services.plus import (
    calculate_daily_snowflakes,
    calculate_plus_expiration,
    get_plus_plan,
    parse_plus_stars_payload,
)


def test_annual_plan_has_duration_and_discount():
    monthly = get_plus_plan()
    annual = get_plus_plan(annual=True)

    assert monthly.annual is False
    assert annual.annual is True
    assert annual.duration_days == 365
    assert annual.price_stars < monthly.price_stars * 12
    assert annual.price_coins < monthly.price_coins * 12


def test_expiration_extends_only_active_subscription():
    now = datetime(2026, 1, 1, 12, 0)
    current = now + timedelta(days=10)

    assert calculate_plus_expiration(current, now, 365) == current + timedelta(days=365)
    assert calculate_plus_expiration(now - timedelta(days=1), now, 30) == now + timedelta(days=30)


def test_daily_snowflakes_require_active_indy_plus():
    now = datetime(2026, 1, 1, 12, 0)

    assert calculate_daily_snowflakes(50, "free", None, now) == 50
    assert calculate_daily_snowflakes(
        50,
        "indy_plus",
        now + timedelta(days=1),
        now,
    ) == 150
    assert calculate_daily_snowflakes(
        50,
        "indy_plus",
        now - timedelta(days=1),
        now,
    ) == 50


def test_stars_payload_supports_monthly_and_annual_plans():
    assert parse_plus_stars_payload("plus_stars_42") == (42, False)
    assert parse_plus_stars_payload("plus_stars_42_annual") == (42, True)
