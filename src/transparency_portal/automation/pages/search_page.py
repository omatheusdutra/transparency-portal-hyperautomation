from __future__ import annotations

import asyncio
import json
import logging
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from playwright.async_api import Locator
from playwright.async_api import TimeoutError as PlaywrightTimeoutError

from transparency_portal.automation.pages.base import BasePage
from transparency_portal.automation.pages.overview_page import PeopleOverviewPage
from transparency_portal.automation.parsers import (
    detect_no_result_message,
    extract_first_result_link,
    parse_search_results_payload,
)
from transparency_portal.domain.entities import SearchCriteria, SearchResultsPayload
from transparency_portal.domain.errors import PortalNavigationError
from transparency_portal.infrastructure.logging import mask_sensitive
from transparency_portal.services.normalization import normalize_document, slugify

logger = logging.getLogger(__name__)


class PersonSearchPage(BasePage):
    async def open(self) -> None:
        overview_page = PeopleOverviewPage(self.page, self.settings)
        await overview_page.open()
        await overview_page.open_physical_person_search()
        await self.dismiss_cookie_banner()

    def search_input_candidates(self) -> list[Locator]:
        return [
            self.page.locator("#termo"),
            self.page.get_by_label(self.regex_text("Nome", "CPF", "NIS")),
            self.page.get_by_placeholder(self.regex_text("Nome", "CPF", "NIS")),
            self.page.locator(
                "input[type='search'], input[name*='termo'], input[id*='termo'], input[name*='nome']"
            ),
        ]

    def search_button_candidates(self) -> list[Locator]:
        regex = self.regex_text("Consultar", "Pesquisar", "Buscar")
        return [
            self.page.locator("#btnConsultarPF"),
            self.page.get_by_role("button", name=regex),
            self.page.get_by_role("link", name=regex),
            self.page.locator("button[type='submit'], form button"),
        ]

    async def submit_search(self, criteria: SearchCriteria) -> SearchResultsPayload:
        last_payload = SearchResultsPayload(total_registros=0, registros=[])
        for attempt in range(1, 3):
            (
                payload,
                response_payload,
                response_url,
                response_status,
            ) = await self._perform_search_request(criteria, attempt=attempt)
            enriched_payload = await self._enrich_search_results_payload(payload, criteria)
            page_message = await self._detect_page_message(criteria)
            last_payload = enriched_payload

            if enriched_payload.registros or enriched_payload.first_result_url:
                if attempt > 1:
                    logger.info(
                        "Portal search recovered after retry",
                        extra={
                            "extra": {
                                "search_mode": criteria.mode.value,
                                "search_value": mask_sensitive(criteria.value),
                                "attempt": attempt,
                                "page_url": self.page.url,
                                "response_total_registros": enriched_payload.total_registros,
                                "response_registros_count": len(enriched_payload.registros),
                                "first_result_url": enriched_payload.first_result_url,
                            }
                        },
                    )
                return enriched_payload

            await self._log_empty_results_diagnostics(
                criteria=criteria,
                attempt=attempt,
                payload=enriched_payload,
                response_payload=response_payload,
                response_url=response_url,
                response_status=response_status,
                page_message=page_message,
            )

            if not self._should_retry_search(page_message, attempt):
                return enriched_payload

            await self._reset_to_search_page()

        return last_payload

    def _is_search_results_response(self, url: str, search_value: str) -> bool:
        if not url.startswith(self.settings.portal_search_api_url):
            return False
        query_params = parse_qs(urlparse(url).query)
        return query_params.get("termo", [None])[0] == search_value

    async def _wait_for_search_results_page(self, search_value: str) -> None:
        await self.page.wait_for_url(
            f"**/pessoa-fisica/busca/lista?termo={search_value}**",
            wait_until="domcontentloaded",
            timeout=self.settings.navigation_timeout_ms,
        )
        await self.wait_for_any(
            [
                self.page.get_by_text(self.regex_text("Resultados")),
                self.page.get_by_text(self.regex_text("Foram encontrados")),
                self.page.get_by_text(
                    self.regex_text("Não foi possível retornar os dados no tempo de resposta solicitado")
                ),
            ],
            timeout=self.settings.navigation_timeout_ms,
        )

    async def _perform_search_request(
        self,
        criteria: SearchCriteria,
        *,
        attempt: int,
    ) -> tuple[SearchResultsPayload, dict, str, int]:
        await self.dismiss_cookie_banner()
        await self.ensure_refine_panel_open()
        await self.page.wait_for_function(
            "() => typeof filtrarPorLetraInicial === 'function' && typeof buscar === 'function'",
            timeout=self.settings.navigation_timeout_ms,
        )
        search_input = await self.wait_for_any(self.search_input_candidates())
        await self.fill_locator(search_input, criteria.value)

        if criteria.social_program_beneficiary_only:
            await self.apply_social_program_filter()

        search_button = await self.wait_for_any(self.search_button_candidates())
        await self.dismiss_cookie_banner()
        async with self.page.expect_response(
            lambda response: self._is_search_results_response(response.url, criteria.value),
            timeout=self.settings.navigation_timeout_ms,
        ) as response_info:
            if attempt == 1:
                await self.click_locator(search_button, force=True)
            else:
                await self.page.evaluate("() => filtrarPorLetraInicial('')")

        response = await response_info.value
        response_payload = await response.json()
        payload = parse_search_results_payload(response_payload)
        logger.info(
            "Portal search response captured",
            extra={
                "extra": {
                    "search_mode": criteria.mode.value,
                    "search_value": mask_sensitive(criteria.value),
                    "attempt": attempt,
                    "trigger_mode": "button_click" if attempt == 1 else "portal_js",
                    "response_url": response.url,
                    "response_status": response.status,
                    "response_total_registros": payload.total_registros,
                    "response_registros_count": len(payload.registros),
                }
            },
        )
        await self._wait_for_search_results_page(criteria.value)
        return payload, response_payload, response.url, response.status

    async def _enrich_search_results_payload(
        self,
        payload: SearchResultsPayload,
        criteria: SearchCriteria,
    ) -> SearchResultsPayload:
        if payload.registros:
            return payload

        deadline_seconds = min(self.settings.operation_timeout_ms / 1000, 8)
        attempts = max(int(deadline_seconds / 0.5), 1)

        for _ in range(attempts):
            html = await self.page.content()
            page_message = detect_no_result_message(html, criteria.value)
            fallback_url = extract_first_result_link(html, self.settings.portal_base_url)

            if fallback_url:
                # Some portal responses emit an intermediate empty API payload even though the
                # rendered results page already contains the detail link we need.
                total_registros = payload.total_registros
                if criteria.mode.value == "name" and page_message and "0 resultados" in page_message:
                    total_registros = 0
                else:
                    total_registros = max(total_registros, 1)

                return SearchResultsPayload(
                    total_registros=total_registros,
                    registros=payload.registros,
                    first_result_url=fallback_url,
                )

            if page_message:
                return payload

            await asyncio.sleep(0.5)

        return payload

    async def _detect_page_message(self, criteria: SearchCriteria) -> str | None:
        return detect_no_result_message(await self.page.content(), criteria.value)

    def _should_retry_search(self, page_message: str | None, attempt: int) -> bool:
        return (
            attempt < 2
            and page_message == "NÃ£o foi possÃ­vel retornar os dados no tempo de resposta solicitado"
        )

    async def _reset_to_search_page(self) -> None:
        logger.warning(
            "Retrying portal search after portal timeout message",
            extra={"extra": {"page_url": self.page.url}},
        )
        await self.page.goto(
            self.settings.portal_search_url,
            wait_until="domcontentloaded",
            timeout=self.settings.navigation_timeout_ms,
        )
        await self.page.wait_for_load_state("load", timeout=self.settings.navigation_timeout_ms)
        try:
            await self.page.wait_for_load_state(
                "networkidle",
                timeout=min(self.settings.operation_timeout_ms, 10000),
            )
        except PlaywrightTimeoutError:
            logger.debug("Search page did not reach networkidle before retry.")
        await self.dismiss_cookie_banner()

    async def _log_empty_results_diagnostics(
        self,
        *,
        criteria: SearchCriteria,
        attempt: int,
        payload: SearchResultsPayload,
        response_payload: dict,
        response_url: str,
        response_status: int,
        page_message: str | None,
    ) -> None:
        html = await self.page.content()
        page_text = await self.page.locator("body").text_content() or ""
        await self._persist_debug_artifacts(criteria, attempt, html)
        logger.warning(
            "Portal search returned empty payload",
            extra={
                "extra": {
                    "search_mode": criteria.mode.value,
                    "search_value": mask_sensitive(criteria.value),
                    "attempt": attempt,
                    "page_url": self.page.url,
                    "response_url": response_url,
                    "response_status": response_status,
                    "response_total_registros": payload.total_registros,
                    "response_registros_count": len(payload.registros),
                    "page_message": page_message,
                    "first_result_url": payload.first_result_url,
                    "response_payload_preview": self._truncate(
                        json.dumps(response_payload, ensure_ascii=False)
                    ),
                    "page_text_preview": self._truncate(" ".join(page_text.split())),
                }
            },
        )

    async def _persist_debug_artifacts(
        self,
        criteria: SearchCriteria,
        attempt: int,
        html: str,
    ) -> None:
        if not self.settings.save_artifacts:
            return

        timestamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
        search_value = (
            normalize_document(criteria.value)
            if criteria.mode.value != "name"
            else slugify(criteria.value)
        )
        prefix = f"search-debug-attempt{attempt}_{criteria.mode.value}_{search_value}_{timestamp}"
        artifacts_dir = Path(self.settings.artifacts_dir)
        await asyncio.to_thread(artifacts_dir.mkdir, parents=True, exist_ok=True)
        await asyncio.to_thread(
            (artifacts_dir / f"{prefix}.html").write_text,
            html,
            encoding="utf-8",
        )
        await asyncio.to_thread(
            (artifacts_dir / f"{prefix}.png").write_bytes,
            await self.screenshot(),
        )

    def _truncate(self, value: str, limit: int = 1200) -> str:
        if len(value) <= limit:
            return value
        return f"{value[:limit]}..."

    async def open_result(self, url: str) -> None:
        await self.page.goto(
            url,
            wait_until="domcontentloaded",
            timeout=self.settings.navigation_timeout_ms,
        )
        await self.dismiss_cookie_banner()
        await self.wait_for_any(
            [
                self.page.locator("#main-content"),
                self.page.get_by_text(
                    self.regex_text(
                        "Pessoa Física",
                        "Panorama da relação da pessoa com o Governo Federal",
                    )
                ),
            ],
            timeout=self.settings.navigation_timeout_ms,
        )

    async def ensure_refine_panel_open(self) -> None:
        if await self.page.locator("#btnConsultarPF").is_visible():
            return

        toggle = self.page.get_by_role(
            "button",
            name=self.regex_text("REFINE A BUSCA", "Refine a Busca"),
        )
        await self.click_locator(toggle.first)
        await self.wait_for_any(
            [
                self.page.locator("#beneficiarioProgramaSocial"),
                self.page.locator("#btnConsultarPF"),
            ],
            timeout=self.settings.navigation_timeout_ms,
        )
        if not await self.page.locator("#beneficiarioProgramaSocial").is_visible() and not await self.page.locator(
            "#btnConsultarPF"
        ).is_visible():
            raise PortalNavigationError(
                "Não foi possível expandir a área de refinamento da busca.",
                code="portal.search.refine_panel_not_open",
                retryable=True,
            )

    async def apply_social_program_filter(self) -> None:
        checkbox = self.page.locator("#beneficiarioProgramaSocial")
        await checkbox.set_checked(True, force=True, timeout=self.settings.operation_timeout_ms)
        if not await checkbox.is_checked():
            raise PortalNavigationError(
                "Não foi possível aplicar o filtro Beneficiário de Programa Social.",
                code="portal.search.social_filter_not_applied",
                retryable=True,
            )
