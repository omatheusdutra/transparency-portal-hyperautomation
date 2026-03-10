from __future__ import annotations

from typing import Protocol

from transparency_portal.domain.entities import ConsultationResult, SearchCriteria


class TransparencyPortalAutomationPort(Protocol):
    async def consult(self, criteria: SearchCriteria, correlation_id: str) -> ConsultationResult:
        """Execute the full consultation flow."""


class HyperautomationArchiverPort(Protocol):
    def archive_consultation(self, payload: dict) -> dict:
        """Persist a consultation payload in external tools such as Google Drive and Sheets."""
