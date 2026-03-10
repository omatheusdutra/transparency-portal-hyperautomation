from __future__ import annotations

from datetime import UTC, datetime

from fastapi.testclient import TestClient

from transparency_portal.api.app import create_app
from transparency_portal.api.dependencies import get_browser_factory, get_use_case
from transparency_portal.domain.entities import ConsultationResult, EvidenceArtifact, PageSection
from transparency_portal.domain.errors import PortalSearchNoResultsError


class FakeBrowserFactory:
    def health_snapshot(self) -> dict[str, int | bool]:
        return {"playwright_started": False, "browser_instances": 0, "max_concurrent_contexts": 4}


class SuccessfulUseCase:
    async def execute(self, criteria, correlation_id: str) -> ConsultationResult:
        now = datetime.now(UTC)
        return ConsultationResult(
            request={
                "search_mode": criteria.mode.value,
                "search_value": criteria.value,
                "social_program_beneficiary_only": criteria.social_program_beneficiary_only,
            },
            person_summary={"resolved_name": "Maria de Souza Silva", "cpf": "12345678901"},
            government_relationship_overview=[
                PageSection(title="Dados básicos", summary={"Nome": "Maria"})
            ],
            benefits=[],
            evidence=EvidenceArtifact(
                filename="evidence.png",
                media_type="image/png",
                captured_at=now,
                sha256="a" * 64,
                base64_content="ZmFrZQ==",
            ),
            execution_metadata={
                "request_id": "req-auto",
                "correlation_id": correlation_id,
                "started_at": now,
                "finished_at": now,
                "total_duration_ms": 10,
                "timings_ms": {"search_submission": 5},
                "headless": True,
                "browser_name": "chromium",
                "portal_url": "https://portaldatransparencia.gov.br/pessoa-fisica/123",
                "page_title": "Pessoa Física - Panorama da relação da pessoa com o Governo Federal",
            },
            errors=[],
        )


class ErrorUseCase:
    async def execute(self, criteria, correlation_id: str) -> ConsultationResult:
        raise PortalSearchNoResultsError(
            f"Foram encontrados 0 resultados para o termo {criteria.value}",
            code="portal.search.no_results",
        )


def test_health_endpoint() -> None:
    app = create_app()
    app.dependency_overrides[get_browser_factory] = lambda: FakeBrowserFactory()

    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_consult_endpoint_success_response() -> None:
    app = create_app()
    app.dependency_overrides[get_use_case] = lambda: SuccessfulUseCase()
    app.dependency_overrides[get_browser_factory] = lambda: FakeBrowserFactory()

    with TestClient(app) as client:
        response = client.post("/consultar", json={"cpf": "12345678901"})

    payload = response.json()
    assert response.status_code == 200
    assert payload["success"] is True
    assert payload["data"]["person_summary"]["resolved_name"] == "Maria de Souza Silva"
    assert payload["evidence_base64"] == "ZmFrZQ=="


def test_consult_endpoint_controlled_error_response() -> None:
    app = create_app()
    app.dependency_overrides[get_use_case] = lambda: ErrorUseCase()
    app.dependency_overrides[get_browser_factory] = lambda: FakeBrowserFactory()

    with TestClient(app) as client:
        response = client.post("/consultar", json={"name": "Inexistente"})

    payload = response.json()
    assert response.status_code == 200
    assert payload["success"] is False
    assert payload["error"]["message"] == "Foram encontrados 0 resultados para o termo Inexistente"
