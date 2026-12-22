"""Compatibility entry point for the IndyCarts application."""

from backend.bot_instance import bot
from backend.indycarts.bot import dp, storage
from backend.indycarts.runner import run
from backend.indycarts.web import app, logger

__all__ = ["app", "bot", "dp", "logger", "run", "storage"]


if __name__ == "__main__":
    run()
