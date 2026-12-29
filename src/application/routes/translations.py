"""Tradução de textos."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request

from application.ai_key import OptionalAiKey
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
    # Sem ela, quem traduz é o modelo local.
    ai_key: OptionalAiKey = None,
) -> TranslationResponse:
    return await controller.translate(body, ai_key)
