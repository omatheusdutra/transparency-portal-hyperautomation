from __future__ import annotations

import pytest

from transparency_portal.automation.portal_client import TransparencyPortalAutomationClient
from transparency_portal.domain.entities import (
    SearchCriteria,
    SearchMode,
    SearchResultRecord,
    SearchResultsPayload,
)
from transparency_portal.domain.errors import PortalResponseTimeoutError, PortalSearchNoResultsError
from transparency_portal.infrastructure.config import Settings
from transparency_portal.services.evidence_service import EvidenceService


class DummyBrowserFactory:
    pass


def build_client() -> TransparencyPortalAutomationClient:
    settings = Settings(
        PORTAL_BASE_URL="https://portaldatransparencia.gov.br",
        PORTAL_SEARCH_URL=(
            "https://portaldatransparencia.gov.br/pessoa-fisica/busca/lista"
            "?pagina=1&tamanhoPagina=10"
        ),
        PORTAL_SEARCH_API_URL="https://busca.portaldatransparencia.gov.br/busca/pessoa-fisica",
        SAVE_ARTIFACTS=False,
    )
    return TransparencyPortalAutomationClient(
        browser_factory=DummyBrowserFactory(),  # type: ignore[arg-type]
        evidence_service=EvidenceService(settings),
        settings=settings,
    )


def test_resolve_result_url_for_name_uses_first_record() -> None:
    client = build_client()
    criteria = SearchCriteria(mode=SearchMode.NAME, value="Maria de Souza Silva")
    payload = SearchResultsPayload(
        total_registros=2,
        registros=[
            SearchResultRecord(sk_pessoa="12025530", nome="PESSOA EXEMPLO"),
            SearchResultRecord(sk_pessoa="28614514", nome="MARIA DE SOUZA SILVA DE SOUZA"),
        ],
    )

    result_url = client._resolve_result_url(criteria, payload)

    assert (
        result_url
        == "https://portaldatransparencia.gov.br/busca/pessoa-fisica/12025530-pessoa-exemplo"
    )


def test_resolve_result_url_for_name_raises_when_no_results() -> None:
    client = build_client()
    criteria = SearchCriteria(mode=SearchMode.NAME, value="Inexistente")
    payload = SearchResultsPayload(total_registros=0, registros=[])

    with pytest.raises(PortalSearchNoResultsError):
        client._resolve_result_url(criteria, payload)


def test_resolve_result_url_for_document_requires_exact_single_result() -> None:
    client = build_client()
    criteria = SearchCriteria(mode=SearchMode.NIS, value="11111111111")

    with pytest.raises(PortalResponseTimeoutError):
        client._resolve_result_url(criteria, SearchResultsPayload(total_registros=0, registros=[]))

    with pytest.raises(PortalResponseTimeoutError):
        client._resolve_result_url(
            criteria,
            SearchResultsPayload(
                total_registros=2,
                registros=[
                    SearchResultRecord(sk_pessoa="1", nome="Pessoa A"),
                    SearchResultRecord(sk_pessoa="2", nome="Pessoa B"),
                ],
            ),
        )


def test_resolve_result_url_uses_rendered_result_link_fallback() -> None:
    client = build_client()
    criteria = SearchCriteria(mode=SearchMode.NIS, value="12345678901")

    result_url = client._resolve_result_url(
        criteria,
        SearchResultsPayload(
            total_registros=0,
            registros=[],
            first_result_url=(
                "https://portaldatransparencia.gov.br/busca/pessoa-fisica/"
                "12025530-maria-de-souza-silva-e-souza"
            ),
        ),
    )

    assert (
        result_url
        == "https://portaldatransparencia.gov.br/busca/pessoa-fisica/12025530-maria-de-souza-silva-e-souza"
    )
