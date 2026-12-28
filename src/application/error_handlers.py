"""O único lugar que transforma erros em respostas HTTP."""

from collections.abc import Mapping

import structlog
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from application.request_id import REQUEST_ID_HEADER
from domain.exceptions import ChicoError

# Cada erro do domínio ganha aqui o seu status, na sprint em que nasce.
STATUS_BY_ERROR: dict[type[ChicoError], int] = {}
DEFAULT_STATUS = 400

HTTP_ERRORS = {
    404: ("not_found", "Endereço não encontrado"),
    405: ("method_not_allowed", "Método não permitido neste endereço"),
}
OTHER_HTTP_ERROR = ("http_error", "Não foi possível concluir o pedido")

log = structlog.get_logger()


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(ChicoError)
    async def handle_chico_error(request: Request, error: ChicoError) -> JSONResponse:
        status = STATUS_BY_ERROR.get(type(error), DEFAULT_STATUS)
        return _problem(request, status, error.code, error.title)

    @app.exception_handler(HTTPException)
    async def handle_http_error(request: Request, error: HTTPException) -> JSONResponse:
        code, title = HTTP_ERRORS.get(error.status_code, OTHER_HTTP_ERROR)
        return _problem(request, error.status_code, code, title, error.headers)

    @app.exception_handler(RequestValidationError)
    async def handle_invalid_request(
        request: Request, error: RequestValidationError
    ) -> JSONResponse:
        # Só os nomes dos campos: o valor pode ser o texto da pessoa.
        fields = [".".join(str(part) for part in item["loc"]) for item in error.errors()]
        log.info("invalid_request", fields=fields)
        return _problem(request, 422, "invalid_request", "Pedido inválido")

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, error: Exception) -> JSONResponse:
        # Roda fora do RequestIdMiddleware. Por isso o código vai à mão no log e no cabeçalho.
        request_id = request.state.request_id
        log.error("unexpected_error", request_id=request_id, error_type=type(error).__name__)
        return _problem(
            request,
            500,
            "internal_error",
            "Algo deu errado por aqui",
            {REQUEST_ID_HEADER: request_id},
        )


def _problem(
    request: Request,
    status: int,
    code: str,
    title: str,
    headers: Mapping[str, str] | None = None,
) -> JSONResponse:
    return JSONResponse(
        {
            "type": "about:blank",
            "title": title,
            "status": status,
            "code": code,
            "request_id": request.state.request_id,
        },
        status_code=status,
        headers=headers,
        media_type="application/problem+json",
    )
