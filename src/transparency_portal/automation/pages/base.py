from __future__ import annotations

import re
from collections.abc import Sequence
from time import monotonic

from playwright.async_api import Error as PlaywrightError
from playwright.async_api import Locator, Page
from playwright.async_api import TimeoutError as PlaywrightTimeoutError

from transparency_portal.domain.errors import PortalNavigationError
from transparency_portal.infrastructure.config import Settings


class BasePage:
    def __init__(self, page: Page, settings: Settings) -> None:
        self.page = page
        self.settings = settings

    async def goto_any(self, urls: Sequence[str]) -> None:
        last_error: Exception | None = None
        for url in urls:
            try:
                await self.page.goto(
                    url,
                    wait_until="domcontentloaded",
                    timeout=self.settings.navigation_timeout_ms,
                )
                await self.page.wait_for_load_state(
                    "networkidle", timeout=self.settings.operation_timeout_ms
                )
                return
            except Exception as exc:
                last_error = exc
        raise PortalNavigationError(
            "Não foi possível abrir a página inicial de consulta do Portal da Transparência.",
            code="portal.navigation.start_failed",
            retryable=True,
            details={"urls": list(urls), "error": str(last_error) if last_error else None},
        )

    async def wait_for_any(
        self, locators: Sequence[Locator], timeout: int | None = None
    ) -> Locator:
        last_error: Exception | None = None
        for locator in locators:
            try:
                await locator.first.wait_for(
                    state="visible",
                    timeout=timeout or self.settings.operation_timeout_ms,
                )
                return locator.first
            except PlaywrightTimeoutError as exc:
                last_error = exc
        raise PortalNavigationError(
            "Não foi possível localizar um elemento esperado na página.",
            code="portal.navigation.locator_not_found",
            retryable=True,
            details={"error": str(last_error) if last_error else None},
        )

    def regex_text(self, *patterns: str) -> re.Pattern[str]:
        return re.compile("|".join(patterns), re.IGNORECASE)

    async def content(self) -> str:
        return await self.page.content()

    async def screenshot(self) -> bytes:
        return await self.page.screenshot(type="png", full_page=True)

    async def dismiss_cookie_banner(self) -> None:
        candidates = [
            self.page.get_by_role("button", name=self.regex_text("Rejeitar cookies opcionais")),
            self.page.locator("button", has_text=self.regex_text("Rejeitar cookies opcionais")),
            self.page.get_by_role("button", name=self.regex_text("Aceitar todos")),
            self.page.locator("button", has_text=self.regex_text("Aceitar todos")),
        ]
        deadline = monotonic() + min(self.settings.operation_timeout_ms, 6000) / 1000
        while monotonic() < deadline:
            for locator in candidates:
                button = locator.first
                try:
                    await button.wait_for(state="visible", timeout=500)
                    await button.click(timeout=1500, force=True)
                    return
                except Exception:
                    continue

        try:
            await self.page.evaluate(
                """
                () => {
                    const labels = ["Rejeitar cookies opcionais", "Aceitar todos"];
                    const elements = Array.from(document.querySelectorAll("button, [role='button'], input[type='button'], input[type='submit']"));
                    for (const label of labels) {
                        const match = elements.find((element) => {
                            const text = (element.innerText || element.textContent || element.value || "").trim();
                            return text.toLowerCase() === label.toLowerCase();
                        });
                        if (match) {
                            match.click();
                            return true;
                        }
                    }
                    return false;
                }
                """
            )
        except Exception:
            return

    def visible_text_locators(self, *patterns: str) -> list[Locator]:
        regex = self.regex_text(*patterns)
        return [
            self.page.get_by_text(regex),
            self.page.locator(f"text=/{regex.pattern}/i"),
        ]

    async def click_locator(self, locator: Locator, *, force: bool = False) -> None:
        await locator.scroll_into_view_if_needed()
        try:
            await locator.click(timeout=self.settings.operation_timeout_ms, force=force)
        except (PlaywrightError, PlaywrightTimeoutError):
            await self.dismiss_cookie_banner()
            await locator.scroll_into_view_if_needed()
            await locator.click(timeout=self.settings.operation_timeout_ms, force=force)

    async def fill_locator(self, locator: Locator, value: str) -> None:
        await locator.scroll_into_view_if_needed()
        try:
            await locator.fill(value, timeout=self.settings.operation_timeout_ms)
        except (PlaywrightError, PlaywrightTimeoutError):
            await self.dismiss_cookie_banner()
            await locator.scroll_into_view_if_needed()
            await locator.fill(value, timeout=self.settings.operation_timeout_ms)

    async def maybe_click(self, locators: Sequence[Locator], *, force: bool = False) -> bool:
        for locator in locators:
            try:
                if await locator.count():
                    await self.click_locator(locator.first, force=force)
                    return True
            except Exception:
                continue
        return False

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(page={self.page}, settings={self.settings!r})"
