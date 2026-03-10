from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from typing import Any


class SearchMode(StrEnum):
    NAME = "name"
    CPF = "cpf"
    NIS = "nis"


@dataclass(slots=True, frozen=True)
class SearchCriteria:
    mode: SearchMode
    value: str
    social_program_beneficiary_only: bool = False
    headless: bool | None = None


@dataclass(slots=True, frozen=True)
class SearchResultRecord:
    sk_pessoa: str
    nome: str
    cpf_nis: str | None = None
    descricao_relacoes_governo_federal: str | None = None


@dataclass(slots=True, frozen=True)
class SearchResultsPayload:
    total_registros: int
    registros: list[SearchResultRecord] = field(default_factory=list)
    first_result_url: str | None = None


@dataclass(slots=True)
class TableData:
    title: str | None
    columns: list[str] = field(default_factory=list)
    rows: list[dict[str, str]] = field(default_factory=list)


@dataclass(slots=True)
class PageSection:
    title: str
    summary: dict[str, str] = field(default_factory=dict)
    tables: list[TableData] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


@dataclass(slots=True)
class BenefitTarget:
    benefit_name: str
    url: str | None = None
    inline_summary: dict[str, str] = field(default_factory=dict)
    inline_notes: list[str] = field(default_factory=list)


@dataclass(slots=True)
class BenefitDetail:
    benefit_name: str
    source_url: str | None = None
    summary: dict[str, str] = field(default_factory=dict)
    sections: list[PageSection] = field(default_factory=list)
    collected_at: datetime | None = None


@dataclass(slots=True)
class EvidenceArtifact:
    filename: str
    media_type: str
    captured_at: datetime
    sha256: str
    base64_content: str


@dataclass(slots=True)
class ExecutionMetadata:
    request_id: str
    correlation_id: str
    started_at: datetime
    finished_at: datetime
    total_duration_ms: int
    timings_ms: dict[str, int]
    headless: bool
    browser_name: str
    portal_url: str
    page_title: str


@dataclass(slots=True)
class ConsultationResult:
    request: dict[str, Any]
    person_summary: dict[str, Any]
    government_relationship_overview: list[PageSection]
    benefits: list[BenefitDetail]
    evidence: EvidenceArtifact
    execution_metadata: dict[str, Any]
    errors: list[dict[str, Any]] = field(default_factory=list)
