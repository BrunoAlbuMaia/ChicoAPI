"""Recusa pedidos de páginas abertas no navegador e de endereços desconhecidos."""

from starlette.datastructures import Headers
from starlette.requests import Request
from starlette.types import ASGIApp, Receive, Scope, Send

from application.problem import problem

LOCAL_HOSTS = frozenset({"127.0.0.1", "localhost"})


class AllowedHostMiddleware:
    """Só atende programas que chamam por um endereço conhecido, e a página /docs da própria API.

    Escutar em 127.0.0.1 não basta: qualquer site aberto no navegador também
    consegue chamar esse endereço.
    """

    def __init__(self, app: ASGIApp, public_host: str | None) -> None:
        self._app = app
        self._hosts = LOCAL_HOSTS | {public_host} if public_host else LOCAL_HOSTS

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http" and not self._is_allowed(Headers(scope=scope)):
            response = problem(Request(scope), 403, "forbidden_origin", "Pedido recusado")
            await response(scope, receive, send)
            return
        await self._app(scope, receive, send)

    def _is_allowed(self, headers: Headers) -> bool:
        host = headers.get("host", "").lower()
        # Um site pode apontar o próprio nome para 127.0.0.1. O Host revela isso.
        if host.split(":")[0] not in self._hosts:
            return False
        # Só navegadores enviam Origin. A /docs envia o endereço da própria API.
        return headers.get("origin") in (None, f"http://{host}")
