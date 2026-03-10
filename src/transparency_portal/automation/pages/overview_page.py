from __future__ import annotations

from urllib.parse import urljoin

from playwright.async_api import Locator
from playwright.async_api import TimeoutError as PlaywrightTimeoutError

from transparency_portal.automation.pages.base import BasePage
from transparency_portal.domain.errors import PortalNavigationError


class PeopleOverviewPage(BasePage):
    async def open(self) -> None:
        last_error: Exception | None = None
        for url in [self.settings.portal_people_overview_url, self.settings.portal_base_url]:
            try:
                await self.page.goto(
                    url,
                    wait_until="domcontentloaded",
                    timeout=self.settings.navigation_timeout_ms,
                )
                await self.dismiss_cookie_banner()
                await self.wait_for_any(
                    self.physical_person_card_candidates(),
                    timeout=self.settings.navigation_timeout_ms,
                )
                return
            except Exception as exc:
                last_error = exc

        raise PortalNavigationError(
            "Não foi possível abrir a página inicial de consulta do Portal da Transparência.",
            code="portal.navigation.start_failed",
            retryable=True,
            details={
                "urls": [
                    self.settings.portal_people_overview_url,
                    self.settings.portal_base_url,
                ],
                "error": str(last_error) if last_error else None,
            },
        )

    def physical_person_card_candidates(self) -> list[Locator]:
        return [
            self.page.locator("a[href*='/pessoa-fisica/busca/lista'] button").first,
            self.page.locator("a[href*='/pessoa-fisica/busca/lista']").first,
            self.page.get_by_role("link", name=self.regex_text("Busca de Pessoa Física")).first,
        ]

    async def open_physical_person_search(self) -> None:
        await self.dismiss_cookie_banner()
        card_link = await self.wait_for_any(self.physical_person_card_candidates())
        target_url = await self._resolve_search_target_url(card_link)
        await self.click_locator(card_link, force=True)
        if "/pessoa-fisica/busca/lista" not in self.page.url:
            try:
                await self.page.wait_for_url(
                    "**/pessoa-fisica/busca/lista**",
                    wait_until="domcontentloaded",
                    timeout=min(10000, self.settings.navigation_timeout_ms),
                )
            except PlaywrightTimeoutError:
                await self.page.goto(
                    target_url,
                    wait_until="domcontentloaded",
                    timeout=self.settings.navigation_timeout_ms,
                )
        await self.page.wait_for_load_state(
            "load",
            timeout=self.settings.navigation_timeout_ms,
        )
        await self.dismiss_cookie_banner()
        await self.wait_for_any(
            [
                self.page.locator("#termo"),
                self.page.locator("#btnConsultarPF"),
            ],
            timeout=self.settings.navigation_timeout_ms,
        )
        if "/pessoa-fisica/busca/lista" not in self.page.url:
            await self.page.goto(
                self.settings.portal_search_url,
                wait_until="domcontentloaded",
                timeout=self.settings.navigation_timeout_ms,
            )
            await self.page.wait_for_load_state(
                "load",
                timeout=self.settings.navigation_timeout_ms,
            )
        await self.dismiss_cookie_banner()
        await self.wait_for_any(
            [
                self.page.locator("#termo"),
                self.page.get_by_role(
                    "button",
                    name=self.regex_text("REFINE A BUSCA", "Refine a Busca"),
                ),
            ],
            timeout=self.settings.navigation_timeout_ms,
        )

        if "/pessoa-fisica/busca/lista" not in self.page.url:
            raise PortalNavigationError(
                "Não foi possível navegar para a tela de Consulta de Pessoa Física.",
                code="portal.navigation.person_search_not_opened",
                retryable=True,
                details={"current_url": self.page.url},
            )

    async def _resolve_search_target_url(self, locator: Locator) -> str:
        href = await locator.get_attribute("href")
        if href:
            return urljoin(self.settings.portal_base_url, href)

        anchor = locator.locator("xpath=ancestor-or-self::a[1]").first
        if await anchor.count():
            anchor_href = await anchor.get_attribute("href")
            if anchor_href:
                return urljoin(self.settings.portal_base_url, anchor_href)

        return self.settings.portal_search_url
