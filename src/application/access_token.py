"""Exige o token de acesso, quando há um configurado."""

import hmac

from starlette.datastructures import Headers
from starlette.requests import Request
from starlette.types import ASGIApp, Receive, Scope, Send

from application.problem import problem

# O Kubernetes confere a saúde sem token.
OPEN_PATHS = frozenset({"/health/live"})


class AccessTokenMiddleware:
    """Confere antes de ler o corpo do pedido: quem não tem o token não gasta memória nem CPU."""

    def __init__(self, app: ASGIApp, token: str) -> None:
        self._app = app
        self._token = token.encode()

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if (
            scope["type"] == "http"
            and scope["path"] not in OPEN_PATHS
            and not self._is_valid(Headers(scope=scope))
        ):
            response = problem(
                Request(scope),
                401,
                "invalid_token",
                "Token de acesso ausente ou inválido",
                {"WWW-Authenticate": "Bearer"},
            )
            await response(scope, receive, send)
            return
        await self._app(scope, receive, send)

    def _is_valid(self, headers: Headers) -> bool:
        scheme, _, token = headers.get("authorization", "").partition(" ")
        # Leva o mesmo tempo com qualquer token errado, para não dar pistas do certo.
        return scheme.lower() == "bearer" and hmac.compare_digest(token.encode(), self._token)
