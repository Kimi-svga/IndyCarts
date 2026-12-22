"""Application runner."""

import uvicorn

from core.config import settings
from indycarts.web import app


def run() -> None:
    uvicorn.run(app, host="0.0.0.0", port=settings.PORT)
