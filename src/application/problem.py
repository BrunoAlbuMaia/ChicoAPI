"""O formato de todos os erros da API."""

from collections.abc import Mapping

from fastapi import Request
from fastapi.responses import JSONResponse


def problem(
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
