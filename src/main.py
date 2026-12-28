"""Cria a API e a coloca no ar."""

import uvicorn
from fastapi import FastAPI

from application.error_handlers import register_error_handlers
from application.request_id import RequestIdMiddleware
from application.routes import health
from bootstrap import prepare
from settings import Settings, load_settings

# Só este computador alcança a API. Ela ainda não pede token.
HOST = "127.0.0.1"


def create_app(settings: Settings) -> FastAPI:
    prepare(settings)

    app = FastAPI(
        title="ChicoAPI",
        # Sem o endereço do OpenAPI, as páginas de documentação também não existem.
        openapi_url=None if settings.is_production else "/openapi.json",
    )
    app.add_middleware(RequestIdMiddleware)
    register_error_handlers(app)
    app.include_router(health.router)
    return app


def main() -> None:
    settings = load_settings()

    # O registro de cada pedido é nosso, com o código dele. O do Uvicorn repetiria a linha.
    uvicorn.run(create_app(settings), host=HOST, port=settings.port, access_log=False)


if __name__ == "__main__":
    main()
