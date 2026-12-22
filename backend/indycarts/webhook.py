def resolve_webhook_url(explicit_url: str | None, render_url: str | None) -> str:
    base_url = (explicit_url or render_url or "").strip().rstrip("/")
    if not base_url:
        raise ValueError("Set WEBHOOK_URL or RENDER_EXTERNAL_URL before starting the bot.")
    if base_url.endswith("/webhook"):
        return base_url
    return f"{base_url}/webhook"
