from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, Request, status
from fastapi.responses import JSONResponse

from transparency_portal.application.mappers import build_error_response, build_success_response
from transparency_portal.application.use_cases import ConsultPersonUseCase
from transparency_portal.domain.errors import PortalAutomationError, TransparencyPortalError
from transparency_portal.infrastructure.browser import BrowserFactory
from transparency_portal.schemas.requests import ConsultationRequest
from transparency_portal.schemas.responses import ConsultationResponse

from .dependencies import get_browser_factory, get_use_case

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/health", tags=["health"])
async def health(browser_factory: BrowserFactory = Depends(get_browser_factory)) -> dict:
    return {
        "status": "ok",
        "browser": browser_factory.health_snapshot(),
    }


@router.post(
    "/consultar",
    response_model=ConsultationResponse,
    tags=["consultation"],
    summary="Executa uma consulta ao Portal da Transparência",
    description=(
        "Pesquisa uma pessoa física no Portal da Transparência por nome, CPF ou NIS, "
        "captura evidência em imagem, converte a screenshot em Base64 e consolida os dados "
        "do panorama com o Governo Federal e dos benefícios encontrados."
    ),
)
async def consult_person(
    payload: ConsultationRequest,
    request: Request,
    use_case: ConsultPersonUseCase = Depends(get_use_case),
) -> ConsultationResponse | JSONResponse:
    correlation_id = request.state.correlation_id
    request_id = request.state.request_id
    criteria = payload.to_criteria()
    try:
        result = await use_case.execute(criteria, correlation_id)
        if isinstance(result.execution_metadata, dict):
            result.execution_metadata["request_id"] = request_id
            result.execution_metadata["correlation_id"] = correlation_id
        return build_success_response(result)
    except TransparencyPortalError as exc:
        logger.warning(
            "Consultation failed with a controlled domain error",
            extra={"extra": {"code": exc.code, "message": exc.message}},
        )
        return build_error_response(exc, request_id=request_id, correlation_id=correlation_id)
    except Exception as exc:
        logger.exception("Unhandled consultation error")
        controlled_error = PortalAutomationError(
            "Erro interno ao executar a consulta automatizada.",
            code="portal.automation.unhandled_error",
            retryable=True,
            details={"reason": str(exc)},
        )
        response = build_error_response(
            controlled_error,
            request_id=request_id,
            correlation_id=correlation_id,
        )
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=response.model_dump(mode="json"),
        )
