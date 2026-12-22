"""Compatibility entry point for the IndyCarts application."""

from bot_instance import bot
from indycarts.bot import dp, storage
from indycarts.runner import run
from indycarts.web import app, logger

__all__ = ["app", "bot", "dp", "logger", "run", "storage"]


if __name__ == "__main__":
    run()
