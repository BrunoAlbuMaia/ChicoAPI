"""Cria a API e a coloca no ar."""

import uvicorn
from fastapi import FastAPI

from application.access_token import AccessTokenMiddleware
from application.allowed_host import AllowedHostMiddleware
from application.controllers.translation_controller import TranslationController
from application.error_handlers import register_error_handlers
from application.request_id import RequestIdMiddleware
from application.routes import health, translations
from bootstrap import build_translation_controller, prepare
from settings import Settings, load_settings

# Sem endereço público, só este computador alcança a API.
LOCAL_ONLY = "127.0.0.1"
EVERY_ADDRESS = "0.0.0.0"  # noqa: S104


def create_app(settings: Settings, translation_controller: TranslationController) -> FastAPI:
    prepare(settings)

    app = FastAPI(
        title="ChicoAPI",
        # Sem o endereço do OpenAPI, as páginas de documentação também não existem.
        openapi_url=None if settings.is_production else "/openapi.json",
    )
    app.state.translation_controller = translation_controller
    # O último acrescentado roda primeiro: até o pedido recusado ganha o seu código.
    if settings.access_token:
        app.add_middleware(AccessTokenMiddleware, token=settings.access_token.get_secret_value())
    app.add_middleware(AllowedHostMiddleware, public_host=settings.public_host)
    app.add_middleware(RequestIdMiddleware)
    register_error_handlers(app)
    app.include_router(health.router)
    app.include_router(translations.router)
    return app


def main() -> None:
    settings = load_settings()
    app = create_app(settings, build_translation_controller(settings))

    # O registro de cada pedido é nosso, com o código dele. O do Uvicorn repetiria a linha.
    host = EVERY_ADDRESS if settings.public_host else LOCAL_ONLY
    uvicorn.run(app, host=host, port=settings.port, access_log=False)


if __name__ == "__main__":
    main()
