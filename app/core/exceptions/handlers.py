from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from app.core.logging.logger import get_correlation_id


class PatientNotFoundError(Exception):
    def __init__(self, patient_code: str) -> None:
        self.patient_code = patient_code
        super().__init__(f"Paciente '{patient_code}' não encontrado")


class AnalysisError(Exception):
    pass


class LLMError(Exception):
    pass


def _error_response(error: str, message: str, status_code: int) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={
            "error": error,
            "message": message,
            "correlation_id": get_correlation_id(),
        },
    )


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(PatientNotFoundError)
    async def patient_not_found_handler(
        request: Request, exc: PatientNotFoundError
    ) -> JSONResponse:
        return _error_response(
            "patient_not_found",
            str(exc),
            404,
        )

    @app.exception_handler(LLMError)
    async def llm_error_handler(request: Request, exc: LLMError) -> JSONResponse:
        return _error_response(
            "llm_unavailable",
            "Serviço de análise temporariamente indisponível",
            503,
        )

    @app.exception_handler(AnalysisError)
    async def analysis_error_handler(request: Request, exc: AnalysisError) -> JSONResponse:
        return _error_response("analysis_error", str(exc), 500)

    @app.exception_handler(ValidationError)
    async def validation_error_handler(request: Request, exc: ValidationError) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={
                "error": "validation_error",
                "message": "Erro de validação nos campos enviados",
                "correlation_id": get_correlation_id(),
                "details": exc.errors(),
            },
        )

    @app.exception_handler(Exception)
    async def generic_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        return _error_response("internal_error", "Erro interno no servidor", 500)
