from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ErrorDetail(BaseModel):
    code: str
    message: str
    retryable: bool = False
    details: dict[str, Any] = Field(default_factory=dict)


class TableModel(BaseModel):
    title: str | None = None
    columns: list[str] = Field(default_factory=list)
    rows: list[dict[str, str]] = Field(default_factory=list)


class SectionModel(BaseModel):
    title: str
    summary: dict[str, str] = Field(default_factory=dict)
    tables: list[TableModel] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)


class BenefitModel(BaseModel):
    benefit_name: str
    source_url: str | None = None
    summary: dict[str, str] = Field(default_factory=dict)
    sections: list[SectionModel] = Field(default_factory=list)
    collected_at: datetime | None = None


class EvidenceMetadataModel(BaseModel):
    filename: str
    media_type: str
    captured_at: datetime
    sha256: str


class ExecutionMetadataModel(BaseModel):
    request_id: str
    correlation_id: str
    started_at: datetime
    finished_at: datetime
    total_duration_ms: int
    timings_ms: dict[str, int] = Field(default_factory=dict)
    headless: bool
    browser_name: str
    portal_url: str


class OverviewModel(BaseModel):
    page_title: str
    sections: list[SectionModel] = Field(default_factory=list)


class ConsultationDataModel(BaseModel):
    request: dict[str, Any]
    person_summary: dict[str, Any]
    government_relationship_overview: OverviewModel
    benefits: list[BenefitModel] = Field(default_factory=list)
    evidence: EvidenceMetadataModel
    execution_metadata: ExecutionMetadataModel
    errors: list[ErrorDetail] = Field(default_factory=list)


class ResponseMetadata(BaseModel):
    request_id: str
    correlation_id: str
    timestamp: datetime
    version: str


class ConsultationResponse(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "success": True,
                    "data": {
                        "request": {
                            "search_mode": "cpf",
                            "search_value": "12345678901",
                            "social_program_beneficiary_only": False,
                        },
                        "person_summary": {
                            "resolved_name": "Maria de Souza Silva",
                            "cpf": "123.***.***-01",
                        },
                        "government_relationship_overview": {
                            "page_title": "Pessoa Física - Panorama da relação da pessoa com o Governo Federal",
                            "sections": [],
                        },
                        "benefits": [],
                        "evidence": {
                            "filename": "cpf_12345678901_20260306T000000Z.png",
                            "media_type": "image/png",
                            "captured_at": "2026-03-06T00:00:00Z",
                            "sha256": "abc",
                        },
                        "execution_metadata": {
                            "request_id": "req-123",
                            "correlation_id": "corr-123",
                            "started_at": "2026-03-06T00:00:00Z",
                            "finished_at": "2026-03-06T00:00:10Z",
                            "total_duration_ms": 10000,
                            "timings_ms": {"search": 1500},
                            "headless": True,
                            "browser_name": "chromium",
                            "portal_url": "https://portaldatransparencia.gov.br",
                        },
                        "errors": [],
                    },
                    "evidence_base64": "iVBOR...",
                    "metadata": {
                        "request_id": "req-123",
                        "correlation_id": "corr-123",
                        "timestamp": "2026-03-06T00:00:10Z",
                        "version": "1.0.0",
                    },
                    "error": None,
                }
            ]
        }
    )

    success: bool
    data: ConsultationDataModel | None = None
    evidence_base64: str | None = None
    metadata: ResponseMetadata
    error: ErrorDetail | None = None
