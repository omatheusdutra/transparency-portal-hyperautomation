from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from playwright.async_api import Browser, BrowserContext, Page, Playwright, async_playwright

from transparency_portal.infrastructure.config import Settings

logger = logging.getLogger(__name__)


class BrowserFactory:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._playwright: Playwright | None = None
        self._browsers: dict[bool, Browser] = {}
        self._startup_lock = asyncio.Lock()
        self._context_limiter = asyncio.Semaphore(settings.max_concurrent_contexts)

    async def _ensure_playwright(self) -> Playwright:
        if self._playwright is not None:
            return self._playwright
        async with self._startup_lock:
            if self._playwright is None:
                self._playwright = await async_playwright().start()
        return self._playwright

    async def _ensure_browser(self, headless: bool) -> Browser:
        if headless in self._browsers:
            return self._browsers[headless]
        playwright = await self._ensure_playwright()
        async with self._startup_lock:
            if headless not in self._browsers:
                launch_args = ["--disable-blink-features=AutomationControlled"]
                if not headless and self._settings.browser_start_maximized:
                    launch_args.append("--start-maximized")
                self._browsers[headless] = await playwright.chromium.launch(
                    headless=headless,
                    channel=self._settings.chromium_channel,
                    args=launch_args,
                )
        return self._browsers[headless]

    @asynccontextmanager
    async def page_session(self, headless: bool) -> AsyncIterator[tuple[BrowserContext, Page]]:
        browser = await self._ensure_browser(headless)
        async with self._context_limiter:
            context_options = {
                "user_agent": self._settings.user_agent,
                "locale": self._settings.locale,
                "timezone_id": self._settings.timezone_id,
                "java_script_enabled": True,
                "ignore_https_errors": True,
            }
            if not headless and self._settings.browser_start_maximized:
                context_options["no_viewport"] = True
            else:
                context_options["viewport"] = {"width": 1440, "height": 2500}

            context = await browser.new_context(**context_options)
            await context.add_init_script("""
                Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
                Object.defineProperty(navigator, 'languages', {
                    get: () => ['pt-BR', 'pt', 'en-US', 'en']
                });
                Object.defineProperty(navigator, 'plugins', {get: () => [1, 2, 3, 4, 5]});
                """)
            page = await context.new_page()
            page.set_default_timeout(self._settings.operation_timeout_ms)
            page.set_default_navigation_timeout(self._settings.navigation_timeout_ms)
            try:
                yield context, page
            finally:
                await self._close_context(context)

    async def close(self) -> None:
        for browser in self._browsers.values():
            try:
                await asyncio.wait_for(
                    browser.close(),
                    timeout=max(self._settings.operation_timeout_ms / 1000, 5),
                )
            except TimeoutError:
                logger.warning("Timed out while closing Playwright browser instance.")
        self._browsers.clear()
        if self._playwright is not None:
            try:
                await asyncio.wait_for(
                    self._playwright.stop(),
                    timeout=max(self._settings.operation_timeout_ms / 1000, 5),
                )
            except TimeoutError:
                logger.warning("Timed out while stopping Playwright runtime.")
            self._playwright = None

    def health_snapshot(self) -> dict[str, int | bool]:
        return {
            "playwright_started": self._playwright is not None,
            "browser_instances": len(self._browsers),
            "max_concurrent_contexts": self._settings.max_concurrent_contexts,
        }

    async def _close_context(self, context: BrowserContext) -> None:
        try:
            await asyncio.wait_for(
                context.close(),
                timeout=max(self._settings.operation_timeout_ms / 1000, 5),
            )
        except TimeoutError:
            logger.warning("Timed out while closing Playwright browser context.")
