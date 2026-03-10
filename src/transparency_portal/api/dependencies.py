from __future__ import annotations

from fastapi import Request

from transparency_portal.application.use_cases import ConsultPersonUseCase
from transparency_portal.infrastructure.browser import BrowserFactory
from transparency_portal.infrastructure.config import Settings, get_settings


def get_app_settings() -> Settings:
    return get_settings()


def get_use_case(request: Request) -> ConsultPersonUseCase:
    return request.app.state.use_case


def get_browser_factory(request: Request) -> BrowserFactory:
    return request.app.state.browser_factory
