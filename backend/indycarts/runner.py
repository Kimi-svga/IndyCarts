"""Application runner."""

import uvicorn

from backend.core.config import settings
from backend.indycarts.web import app


def run() -> None:
    uvicorn.run(app, host="0.0.0.0", port=settings.PORT)
