"""Cria a API e a coloca no ar."""

import uvicorn
from fastapi import FastAPI

from application.controllers.translation_controller import TranslationController
from application.error_handlers import register_error_handlers
from application.local_only import LocalOnlyMiddleware
from application.request_id import RequestIdMiddleware
from application.routes import health, translations
from bootstrap import build_translation_controller, prepare
from settings import Settings, load_settings

# Só este computador alcança a API. Ela ainda não pede token.
HOST = "127.0.0.1"


def create_app(settings: Settings, translation_controller: TranslationController) -> FastAPI:
    prepare(settings)

    app = FastAPI(
        title="ChicoAPI",
        # Sem o endereço do OpenAPI, as páginas de documentação também não existem.
        openapi_url=None if settings.is_production else "/openapi.json",
    )
    app.state.translation_controller = translation_controller
    # O último acrescentado roda primeiro: até o pedido recusado ganha o seu código.
    app.add_middleware(LocalOnlyMiddleware)
    app.add_middleware(RequestIdMiddleware)
    register_error_handlers(app)
    app.include_router(health.router)
    app.include_router(translations.router)
    return app


def main() -> None:
    settings = load_settings()
    app = create_app(settings, build_translation_controller(settings))

    # O registro de cada pedido é nosso, com o código dele. O do Uvicorn repetiria a linha.
    uvicorn.run(app, host=HOST, port=settings.port, access_log=False)


if __name__ == "__main__":
    main()
