from __future__ import annotations

import pytest
from pydantic import ValidationError

from transparency_portal.domain.entities import SearchMode
from transparency_portal.schemas.requests import ConsultationRequest


def test_request_accepts_exactly_one_identifier() -> None:
    payload = ConsultationRequest(cpf="123.456.789-01")
    criteria = payload.to_criteria()

    assert criteria.mode == SearchMode.CPF
    assert criteria.value == "12345678901"


def test_request_rejects_multiple_identifiers() -> None:
    with pytest.raises(ValidationError):
        ConsultationRequest(cpf="12345678901", nis="12345678901")


def test_request_normalizes_name() -> None:
    payload = ConsultationRequest(name="  Maria   da Silva  ")

    assert payload.to_criteria().value == "Maria da Silva"
