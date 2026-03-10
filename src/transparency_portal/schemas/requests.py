from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, model_validator

from transparency_portal.domain.entities import SearchCriteria, SearchMode
from transparency_portal.services.normalization import normalize_document, normalize_name


class ConsultationRequest(BaseModel):
    model_config = ConfigDict(
        populate_by_name=True,
        json_schema_extra={
            "examples": [
                {
                    "cpf": "12345678901",
                    "social_program_beneficiary_only": False,
                    "headless": True,
                },
                {
                    "name": "Maria de Souza Silva",
                    "social_program_beneficiary_only": True,
                },
            ]
        },
    )

    name: str | None = Field(default=None, alias="nome", min_length=3, max_length=180)
    cpf: str | None = Field(default=None, min_length=11, max_length=14)
    nis: str | None = Field(default=None, min_length=11, max_length=14)
    social_program_beneficiary_only: bool = Field(
        default=False,
        alias="beneficiario_programa_social",
    )
    headless: bool | None = Field(
        default=None,
        description="Override opcional do modo headless para a execução atual.",
    )

    @model_validator(mode="after")
    def validate_input(self) -> ConsultationRequest:
        informed = [bool(self.name), bool(self.cpf), bool(self.nis)]
        if sum(informed) != 1:
            raise ValueError("Informe exatamente um entre name/nome, cpf ou nis.")
        if self.cpf and len(normalize_document(self.cpf)) != 11:
            raise ValueError("CPF deve conter 11 dígitos.")
        if self.nis and len(normalize_document(self.nis)) != 11:
            raise ValueError("NIS deve conter 11 dígitos.")
        return self

    def to_criteria(self) -> SearchCriteria:
        if self.name:
            return SearchCriteria(
                mode=SearchMode.NAME,
                value=normalize_name(self.name),
                social_program_beneficiary_only=self.social_program_beneficiary_only,
                headless=self.headless,
            )
        if self.cpf:
            return SearchCriteria(
                mode=SearchMode.CPF,
                value=normalize_document(self.cpf),
                social_program_beneficiary_only=self.social_program_beneficiary_only,
                headless=self.headless,
            )
        return SearchCriteria(
            mode=SearchMode.NIS,
            value=normalize_document(self.nis or ""),
            social_program_beneficiary_only=self.social_program_beneficiary_only,
            headless=self.headless,
        )
