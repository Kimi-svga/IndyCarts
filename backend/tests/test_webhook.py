import pytest

from backend.indycarts.webhook import resolve_webhook_url


def test_explicit_webhook_url_has_priority() -> None:
    assert resolve_webhook_url(
        "https://example.com/", "https://render.example.com"
    ) == "https://example.com/webhook"


def test_render_url_is_used_as_fallback() -> None:
    assert resolve_webhook_url(
        None, "https://example.onrender.com/"
    ) == "https://example.onrender.com/webhook"


def test_webhook_path_is_not_duplicated() -> None:
    assert resolve_webhook_url(
        "https://example.com/webhook/", None
    ) == "https://example.com/webhook"


def test_missing_webhook_url_is_an_actionable_error() -> None:
    with pytest.raises(ValueError, match="WEBHOOK_URL or RENDER_EXTERNAL_URL"):
        resolve_webhook_url(None, None)
