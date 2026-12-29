"""Tradução de textos."""

from typing import Annotated

from fastapi import APIRouter, Depends, Header, Request

from application.controllers.translation_controller import TranslationController
from application.schemas import TranslationRequest, TranslationResponse

router = APIRouter(prefix="/v1/translations", tags=["Tradução"])


def get_controller(request: Request) -> TranslationController:
    controller: TranslationController = request.app.state.translation_controller
    return controller


@router.post("", summary="Traduz um texto entre português e inglês")
async def translate(
    body: TranslationRequest,
    controller: Annotated[TranslationController, Depends(get_controller)],
    # No cabeçalho, e não no corpo: o corpo é o que mais acaba copiado em testes e exemplos.
    ai_key: Annotated[
        str | None,
        Header(
            alias="X-AI-Key",
            pattern=r"^[\x21-\x7e]{1,300}$",
            description="Sua chave da OpenAI. Sem ela, quem traduz é o modelo local.",
        ),
    ] = None,
) -> TranslationResponse:
    return await controller.translate(body, ai_key)
