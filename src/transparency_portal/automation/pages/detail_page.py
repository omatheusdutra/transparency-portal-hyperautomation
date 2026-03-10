from __future__ import annotations

from datetime import UTC, datetime
from urllib.parse import urljoin

from playwright.async_api import Error as PlaywrightError
from playwright.async_api import Page

from transparency_portal.automation.pages.base import BasePage
from transparency_portal.automation.parsers import parse_benefit_detail_page
from transparency_portal.domain.entities import BenefitDetail, BenefitTarget
from transparency_portal.domain.errors import PortalParsingError


class PersonDetailPage(BasePage):
    async def ensure_loaded(self) -> None:
        locator = await self.wait_for_any(
            self.visible_text_locators(
                "Panorama da relação da pessoa com o Governo Federal",
                "Pessoa Física",
            )
        )
        await locator.wait_for(state="visible", timeout=self.settings.operation_timeout_ms)

    async def collect_benefit_details(self, benefit_target: BenefitTarget) -> BenefitDetail:
        if benefit_target.url:
            benefit_page = await self.page.context.new_page()
            try:
                return await self._collect_from_dedicated_page(benefit_page, benefit_target)
            finally:
                await benefit_page.close()

        resolved_url = await self._resolve_benefit_url_from_current_page(
            benefit_target.benefit_name
        )
        if resolved_url is None:
            raise PortalParsingError(
                f"Não foi possível localizar o link de detalhamento do benefício {benefit_target.benefit_name}.",
                code="portal.benefit.detail_link_not_found",
                retryable=True,
                details={"benefit_name": benefit_target.benefit_name},
            )

        benefit_page = await self.page.context.new_page()
        try:
            return await self._collect_from_dedicated_page(
                benefit_page,
                BenefitTarget(
                    benefit_name=benefit_target.benefit_name,
                    url=resolved_url,
                    inline_summary=benefit_target.inline_summary,
                    inline_notes=benefit_target.inline_notes,
                ),
            )
        finally:
            await benefit_page.close()

    async def _collect_from_dedicated_page(
        self,
        benefit_page: Page,
        benefit_target: BenefitTarget,
    ) -> BenefitDetail:
        try:
            await benefit_page.goto(
                benefit_target.url or self.page.url,
                wait_until="domcontentloaded",
                timeout=self.settings.navigation_timeout_ms,
            )
            await benefit_page.locator("#main-content").wait_for(
                state="visible",
                timeout=self.settings.navigation_timeout_ms,
            )
        except PlaywrightError:
            fallback_url = await self._resolve_benefit_url_from_current_page(
                benefit_target.benefit_name
            )
            if fallback_url is None:
                raise
            await benefit_page.goto(
                fallback_url,
                wait_until="domcontentloaded",
                timeout=self.settings.navigation_timeout_ms,
            )
            await benefit_page.locator("#main-content").wait_for(
                state="visible",
                timeout=self.settings.navigation_timeout_ms,
            )

        detail = parse_benefit_detail_page(
            await benefit_page.content(),
            benefit_target.benefit_name,
            benefit_page.url,
        )
        if not detail.summary and not detail.sections:
            raise PortalParsingError(
                f"Não foi possível coletar o detalhamento do benefício {benefit_target.benefit_name}.",
                code="portal.benefit.detail_parse_failed",
                retryable=True,
                details={
                    "benefit_name": benefit_target.benefit_name,
                    "source_url": benefit_page.url,
                },
            )
        detail.collected_at = datetime.now(UTC)
        return detail

    async def _resolve_benefit_url_from_current_page(self, benefit_name: str) -> str | None:
        patterns = [benefit_name]
        if benefit_name == "Bolsa Família":
            patterns.insert(0, "Beneficiário de Bolsa Família")

        cards = self.page.locator(".br-table")
        for index in range(await cards.count()):
            card = cards.nth(index)
            card_text = await card.inner_text()
            if not any(pattern.lower() in card_text.lower() for pattern in patterns):
                continue
            link = card.locator("a[href*='/beneficios/']").first
            href = await link.get_attribute("href")
            if href:
                return urljoin(self.page.url, href)
        return None
