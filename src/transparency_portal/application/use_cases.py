from __future__ import annotations

import asyncio
import logging
from datetime import UTC, datetime

from transparency_portal.domain.entities import ConsultationResult, SearchCriteria
from transparency_portal.domain.errors import PortalResponseTimeoutError, TransparencyPortalError
from transparency_portal.domain.ports import TransparencyPortalAutomationPort
from transparency_portal.infrastructure.logging import mask_sensitive

logger = logging.getLogger(__name__)


class ConsultPersonUseCase:
    def __init__(
        self,
        automation: TransparencyPortalAutomationPort,
        consultation_timeout_seconds: int,
    ) -> None:
        self._automation = automation
        self._consultation_timeout_seconds = consultation_timeout_seconds

    async def execute(self, criteria: SearchCriteria, correlation_id: str) -> ConsultationResult:
        started_at = datetime.now(UTC)
        try:
            async with asyncio.timeout(self._consultation_timeout_seconds):
                return await self._automation.consult(criteria, correlation_id)
        except TimeoutError as exc:
            logger.warning(
                "Consultation timed out",
                extra={
                    "extra": {
                        "search_mode": criteria.mode.value,
                        "search_value": mask_sensitive(criteria.value),
                        "timeout_seconds": self._consultation_timeout_seconds,
                    }
                },
            )
            raise PortalResponseTimeoutError(
                "Não foi possível retornar os dados no tempo de resposta solicitado",
                code="portal.consultation.timeout",
                retryable=True,
                details={
                    "search_mode": criteria.mode.value,
                    "elapsed_ms": int((datetime.now(UTC) - started_at).total_seconds() * 1000),
                },
            ) from exc
        except TransparencyPortalError:
            raise
