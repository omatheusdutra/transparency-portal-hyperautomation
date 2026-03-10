from __future__ import annotations

import uvicorn

from transparency_portal.api.app import create_app
from transparency_portal.infrastructure.config import get_settings

app = create_app()


def run() -> None:
    settings = get_settings()
    uvicorn.run(
        "transparency_portal.main:app",
        host=settings.host,
        port=settings.port,
        reload=False,
        factory=False,
    )
