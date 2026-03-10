from __future__ import annotations

import base64
import hashlib
from datetime import UTC, datetime
from pathlib import Path

from transparency_portal.domain.entities import EvidenceArtifact, SearchCriteria
from transparency_portal.infrastructure.config import Settings
from transparency_portal.services.normalization import normalize_document, slugify


class EvidenceService:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def build_evidence(self, screenshot_bytes: bytes, criteria: SearchCriteria) -> EvidenceArtifact:
        captured_at = datetime.now(UTC)
        prefix = (
            normalize_document(criteria.value)
            if criteria.mode.value != "name"
            else slugify(criteria.value)
        )
        filename = f"{criteria.mode.value}_{prefix}_{captured_at.strftime('%Y%m%dT%H%M%SZ')}.png"
        encoded = base64.b64encode(screenshot_bytes).decode("ascii")
        digest = hashlib.sha256(screenshot_bytes).hexdigest()
        artifact = EvidenceArtifact(
            filename=filename,
            media_type="image/png",
            captured_at=captured_at,
            sha256=digest,
            base64_content=encoded,
        )
        if self._settings.save_artifacts:
            self._persist_artifact(filename, screenshot_bytes)
        return artifact

    def _persist_artifact(self, filename: str, content: bytes) -> None:
        destination = Path(self._settings.artifacts_dir) / filename
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(content)
