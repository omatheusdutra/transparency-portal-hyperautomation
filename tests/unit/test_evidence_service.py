from __future__ import annotations

from transparency_portal.domain.entities import SearchCriteria, SearchMode
from transparency_portal.infrastructure.config import Settings
from transparency_portal.services.evidence_service import EvidenceService


def test_evidence_service_builds_base64_and_checksum() -> None:
    settings = Settings(SAVE_ARTIFACTS=False, ARTIFACTS_DIR="artifacts")
    service = EvidenceService(settings)
    criteria = SearchCriteria(mode=SearchMode.CPF, value="12345678901")

    artifact = service.build_evidence(b"fake-png-bytes", criteria)

    assert artifact.filename.startswith("cpf_12345678901_")
    assert artifact.media_type == "image/png"
    assert artifact.base64_content
    assert len(artifact.sha256) == 64
