from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI

from transparency_portal.api.middleware import CorrelationIdMiddleware
from transparency_portal.api.routes import router
from transparency_portal.application.use_cases import ConsultPersonUseCase
from transparency_portal.automation.portal_client import TransparencyPortalAutomationClient
from transparency_portal.infrastructure.browser import BrowserFactory
from transparency_portal.infrastructure.config import get_settings
from transparency_portal.infrastructure.logging import configure_logging
from transparency_portal.services.evidence_service import EvidenceService


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    configure_logging(settings.log_level)
    browser_factory = BrowserFactory(settings)
    evidence_service = EvidenceService(settings)
    automation_client = TransparencyPortalAutomationClient(
        browser_factory, evidence_service, settings
    )
    use_case = ConsultPersonUseCase(
        automation=automation_client,
        consultation_timeout_seconds=settings.consultation_timeout_seconds,
    )

    app.state.settings = settings
    app.state.browser_factory = browser_factory
    app.state.use_case = use_case
    yield
    await browser_factory.close()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
    )
    app.add_middleware(CorrelationIdMiddleware)
    app.include_router(router, prefix=settings.api_prefix)
    return app
