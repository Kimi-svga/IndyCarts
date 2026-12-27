"""FastAPI application, webhook and frontend mounting."""

from contextlib import asynccontextmanager
from pathlib import Path

from aiogram import types
from fastapi import FastAPI, Request, Response
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.api import router as api_router
from backend.bot_instance import bot
from backend.core.config import settings
from backend.core.logger import setup_logger
from backend.core.version import APP_VERSION
from backend.db.session import close_db, init_db
from backend.indycarts.bot import dp
from backend.indycarts.tasks import (
    BackgroundTaskRegistry,
    cursed_cards_task,
    save_prices_task,
    market_task,
    loan_check_task,
    subscription_check_task,
    plus_monthly_rewards_task,
    pvp_season_task,
    pvp_timeout_task,
    auction_close_task,
    daily_stats_task,
    ban_expire_task,
    tickets_auto_close_task,
    clan_invites_expire_task,
    clan_weekly_reset_task,
    daily_reward_notification_task,
    inactivity_notification_task,
    plus_daily_case_notification_task,
)
from backend.indycarts.webhook import resolve_webhook_url

logger = setup_logger()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f"🚀 Запуск Indy Carts v{APP_VERSION} (Visual Merge)...")
    webhook_url = resolve_webhook_url(settings.WEBHOOK_URL, settings.RENDER_EXTERNAL_URL)

    registry = BackgroundTaskRegistry()

    # ═══ БД ═══
    await init_db()

    # ═══ Cron-задачи ═══
    registry.spawn(save_prices_task(), name="save_prices")
    registry.spawn(market_task(), name="market")
    registry.spawn(loan_check_task(), name="loan_check")
    registry.spawn(subscription_check_task(), name="subscription_check")
    registry.spawn(plus_monthly_rewards_task(), name="plus_monthly")
    registry.spawn(pvp_season_task(), name="pvp_season")
    registry.spawn(pvp_timeout_task(), name="pvp_timeout")
    registry.spawn(auction_close_task(), name="auction_close")
    registry.spawn(daily_stats_task(), name="daily_stats")
    registry.spawn(ban_expire_task(), name="ban_expire")
    registry.spawn(tickets_auto_close_task(), name="tickets_auto_close")
    registry.spawn(clan_invites_expire_task(), name="clan_invites_expire")
    registry.spawn(cursed_cards_task(), name="cursed_cards") # 👈 ДОБАВИЛИ
    registry.spawn(clan_weekly_reset_task(), name="clan_weekly_reset")
    registry.spawn(daily_reward_notification_task(), name="daily_reward_notification")
    registry.spawn(plus_daily_case_notification_task(), name="plus_daily_case_notification")
    registry.spawn(inactivity_notification_task(), name="inactivity_notification")
    # ═══ Webhook ═══
    try:
        await bot.delete_webhook(drop_pending_updates=True)
    except Exception:
        pass

    await bot.set_webhook(
        url=webhook_url,
        secret_token=settings.WEBHOOK_SECRET,
        drop_pending_updates=True,
        allowed_updates=["message", "callback_query", "pre_checkout_query"],
    )
    logger.info(f"✅ Вебхук: {webhook_url}")

    yield

    # ═══ SHUTDOWN — жёсткий ═══
    logger.info("🛑 Shutdown начат...")
    await registry.shutdown(timeout=5.0)

    try:
        await bot.delete_webhook()
        logger.info("✅ Вебхук удалён")
    except Exception as e:
        logger.error(f"Вебхук: {e}")

    try:
        await bot.session.close()
        logger.info("✅ Bot session закрыта")
    except Exception as e:
        logger.error(f"Bot session: {e}")

    try:
        await close_db()
        logger.info("✅ DB закрыта")
    except Exception as e:
        logger.error(f"DB: {e}")

    logger.info("🛑 Остановлен полностью")


app = FastAPI(title="Indy Carts", version=APP_VERSION, lifespan=lifespan)


# ═════════════════════════════════════════════
# WEBHOOK (бот)
# ═════════════════════════════════════════════

@app.post("/webhook")
async def webhook(request: Request) -> Response:
    if request.headers.get("X-Telegram-Bot-Api-Secret-Token") != settings.WEBHOOK_SECRET:
        return Response(status_code=403)

    try:
        data = await request.json()
        update = types.Update.model_validate(data, context={"bot": bot})
        await dp.feed_update(bot, update)
    except Exception as e:
        logger.error(f"❌ Webhook: {e}")

    return Response(status_code=200)


@app.get("/health")
async def health() -> dict:
    try:
        info = await bot.get_webhook_info()
        me = await bot.get_me()
        return {
            "status": "ok",
            "version": APP_VERSION,
            "bot": me.username,
            "webhook": info.url,
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}


# ═════════════════════════════════════════════
# API (Visual Merge)
# ═════════════════════════════════════════════


if not getattr(api_router, "_vm_attached", False):
    app.include_router(api_router)
    api_router._vm_attached = True
    logger.info("✅ API router подключён")
else:
    logger.warning("⚠️ API router уже подключён — пропуск")


# ═════════════════════════════════════════════
# FRONTEND (Visual Merge)
# ═════════════════════════════════════════════

FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if not FRONTEND_DIST.exists():
    FRONTEND_DIST = Path("/app/frontend/dist")

if FRONTEND_DIST.exists():
    logger.info(f"📱 Frontend: {FRONTEND_DIST}")

    assets_dir = FRONTEND_DIST / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        if full_path.startswith(("api/", "webhook", "health")):
            return Response(status_code=404)
        index = FRONTEND_DIST / "index.html"
        if index.exists():
            return FileResponse(index)
        return Response(status_code=404)

    @app.get("/")
    async def serve_root():
        return FileResponse(FRONTEND_DIST / "index.html")

else:
    logger.warning(f"⚠️ Frontend not built: {FRONTEND_DIST}")

    @app.get("/")
    async def root():
        return {"status": "ok", "service": "IndyCarts", "message": "Visual Merge not built yet"}
