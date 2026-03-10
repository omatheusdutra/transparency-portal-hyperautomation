from __future__ import annotations

import logging
from datetime import UTC, datetime

from transparency_portal.automation.pages.detail_page import PersonDetailPage
from transparency_portal.automation.pages.search_page import PersonSearchPage
from transparency_portal.automation.parsers import build_person_detail_url, parse_person_detail_page
from transparency_portal.domain.entities import (
    ConsultationResult,
    SearchCriteria,
    SearchResultsPayload,
)
from transparency_portal.domain.errors import PortalResponseTimeoutError, PortalSearchNoResultsError
from transparency_portal.infrastructure.browser import BrowserFactory
from transparency_portal.infrastructure.config import Settings
from transparency_portal.infrastructure.logging import mask_sensitive
from transparency_portal.services.evidence_service import EvidenceService
from transparency_portal.services.normalization import build_request_snapshot
from transparency_portal.services.timing import TimingRecorder

logger = logging.getLogger(__name__)


class TransparencyPortalAutomationClient:
    def __init__(
        self,
        browser_factory: BrowserFactory,
        evidence_service: EvidenceService,
        settings: Settings,
    ) -> None:
        self._browser_factory = browser_factory
        self._evidence_service = evidence_service
        self._settings = settings

    async def consult(self, criteria: SearchCriteria, correlation_id: str) -> ConsultationResult:
        started_at = datetime.now(UTC)
        timings = TimingRecorder()
        headless = (
            self._settings.default_headless if criteria.headless is None else criteria.headless
        )
        logger.info(
            "Starting Portal da Transparencia consultation",
            extra={
                "extra": {
                    "search_mode": criteria.mode.value,
                    "search_value": mask_sensitive(criteria.value),
                    "headless": headless,
                    "correlation_id": correlation_id,
                }
            },
        )

        async with self._browser_factory.page_session(headless=headless) as (_, page):
            search_page = PersonSearchPage(page, self._settings)
            detail_page = PersonDetailPage(page, self._settings)

            with timings.track("portal_open"):
                await search_page.open()

            with timings.track("search_submission"):
                search_payload = await search_page.submit_search(criteria)

            with timings.track("select_first_result"):
                result_url = self._resolve_result_url(criteria, search_payload)
                await search_page.open_result(result_url)

            with timings.track("detail_page"):
                await detail_page.ensure_loaded()
                detail_html = await detail_page.content()

            page_title, person_summary, overview_sections, benefit_targets = (
                parse_person_detail_page(
                    detail_html,
                    page.url,
                )
            )

            with timings.track("evidence_capture"):
                evidence = self._evidence_service.build_evidence(
                    await detail_page.screenshot(), criteria
                )

            benefits = []
            with timings.track("benefits"):
                for benefit_target in benefit_targets:
                    benefit_detail = await detail_page.collect_benefit_details(benefit_target)
                    benefits.append(benefit_detail)

        finished_at = datetime.now(UTC)
        request_id = f"req-{started_at.strftime('%Y%m%d%H%M%S%f')}"

        return ConsultationResult(
            request=build_request_snapshot(criteria),
            person_summary=person_summary,
            government_relationship_overview=overview_sections,
            benefits=benefits,
            evidence=evidence,
            execution_metadata={
                "request_id": request_id,
                "correlation_id": correlation_id,
                "started_at": started_at,
                "finished_at": finished_at,
                "total_duration_ms": int((finished_at - started_at).total_seconds() * 1000),
                "timings_ms": timings.timings,
                "headless": headless,
                "browser_name": "chromium",
                "portal_url": page.url,
                "page_title": page_title,
            },
            errors=[],
        )

    def _resolve_result_url(
        self,
        criteria: SearchCriteria,
        payload: SearchResultsPayload,
    ) -> str:
        if payload.first_result_url:
            return payload.first_result_url

        if criteria.mode.value == "name":
            if payload.total_registros == 0 or not payload.registros:
                raise PortalSearchNoResultsError(
                    f"Foram encontrados 0 resultados para o termo {criteria.value}",
                    code="portal.search.no_results",
                    details={"search_mode": criteria.mode.value},
                )
        elif payload.total_registros != 1 or not payload.registros:
            raise PortalResponseTimeoutError(
                "Não foi possível retornar os dados no tempo de resposta solicitado",
                code="portal.search.response_timeout",
                retryable=True,
                details={
                    "search_mode": criteria.mode.value,
                    "total_registros": payload.total_registros,
                },
            )

        return build_person_detail_url(self._settings.portal_base_url, payload.registros[0])
