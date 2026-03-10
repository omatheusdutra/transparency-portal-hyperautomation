from __future__ import annotations

from datetime import UTC, datetime

from transparency_portal import __version__
from transparency_portal.domain.entities import (
    BenefitDetail,
    ConsultationResult,
    PageSection,
    TableData,
)
from transparency_portal.domain.errors import TransparencyPortalError
from transparency_portal.schemas.responses import (
    BenefitModel,
    ConsultationDataModel,
    ConsultationResponse,
    ErrorDetail,
    EvidenceMetadataModel,
    ExecutionMetadataModel,
    OverviewModel,
    ResponseMetadata,
    SectionModel,
    TableModel,
)


def _table_to_model(table: TableData) -> TableModel:
    return TableModel(title=table.title, columns=table.columns, rows=table.rows)


def _section_to_model(section: PageSection) -> SectionModel:
    return SectionModel(
        title=section.title,
        summary=section.summary,
        tables=[_table_to_model(table) for table in section.tables],
        notes=section.notes,
    )


def _benefit_to_model(benefit: BenefitDetail) -> BenefitModel:
    return BenefitModel(
        benefit_name=benefit.benefit_name,
        source_url=benefit.source_url,
        summary=benefit.summary,
        sections=[_section_to_model(section) for section in benefit.sections],
        collected_at=benefit.collected_at,
    )


def build_success_response(result: ConsultationResult) -> ConsultationResponse:
    metadata = result.execution_metadata
    page_title = metadata.get(
        "page_title",
        "Pessoa Física - Panorama da relação da pessoa com o Governo Federal",
    )
    return ConsultationResponse(
        success=True,
        data=ConsultationDataModel(
            request=result.request,
            person_summary=result.person_summary,
            government_relationship_overview=OverviewModel(
                page_title=page_title,
                sections=[
                    _section_to_model(section)
                    for section in result.government_relationship_overview
                ],
            ),
            benefits=[_benefit_to_model(benefit) for benefit in result.benefits],
            evidence=EvidenceMetadataModel(
                filename=result.evidence.filename,
                media_type=result.evidence.media_type,
                captured_at=result.evidence.captured_at,
                sha256=result.evidence.sha256,
            ),
            execution_metadata=ExecutionMetadataModel(
                request_id=metadata["request_id"],
                correlation_id=metadata["correlation_id"],
                started_at=metadata["started_at"],
                finished_at=metadata["finished_at"],
                total_duration_ms=metadata["total_duration_ms"],
                timings_ms=metadata["timings_ms"],
                headless=metadata["headless"],
                browser_name=metadata["browser_name"],
                portal_url=metadata["portal_url"],
            ),
            errors=[],
        ),
        evidence_base64=result.evidence.base64_content,
        metadata=ResponseMetadata(
            request_id=metadata["request_id"],
            correlation_id=metadata["correlation_id"],
            timestamp=datetime.now(UTC),
            version=__version__,
        ),
        error=None,
    )


def build_error_response(
    error: TransparencyPortalError,
    *,
    request_id: str,
    correlation_id: str,
) -> ConsultationResponse:
    return ConsultationResponse(
        success=False,
        data=None,
        evidence_base64=None,
        metadata=ResponseMetadata(
            request_id=request_id,
            correlation_id=correlation_id,
            timestamp=datetime.now(UTC),
            version=__version__,
        ),
        error=ErrorDetail(
            code=error.code,
            message=error.message,
            retryable=error.retryable,
            details=error.details,
        ),
    )
