from __future__ import annotations

import re
import unicodedata
from typing import Any

from transparency_portal.domain.entities import SearchCriteria, SearchMode


def normalize_document(value: str) -> str:
    return "".join(character for character in value if character.isdigit())


def mask_document(value: str | None) -> str | None:
    if value is None:
        return None
    digits = normalize_document(value)
    if not digits:
        return None
    if len(digits) == 11:
        return f"{digits[:3]}.***.***-{digits[-2:]}"
    return f"{'*' * max(len(digits) - 4, 0)}{digits[-4:]}"


def normalize_name(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def slugify(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value)
    normalized = normalized.encode("ascii", "ignore").decode("ascii")
    normalized = re.sub(r"[^a-zA-Z0-9]+", "-", normalized)
    return normalized.strip("-").lower()


def normalize_label(label: str) -> str:
    normalized = unicodedata.normalize("NFKD", label)
    normalized = normalized.encode("ascii", "ignore").decode("ascii")
    normalized = re.sub(r"[^a-zA-Z0-9]+", "_", normalized).strip("_").lower()
    return normalized


def build_request_snapshot(criteria: SearchCriteria) -> dict[str, Any]:
    display_value = (
        normalize_name(criteria.value)
        if criteria.mode == SearchMode.NAME
        else normalize_document(criteria.value)
    )
    return {
        "search_mode": criteria.mode.value,
        "search_value": display_value,
        "social_program_beneficiary_only": criteria.social_program_beneficiary_only,
    }


def coerce_summary_keys(data: dict[str, str]) -> dict[str, str]:
    return {normalize_label(key): value for key, value in data.items() if value}
