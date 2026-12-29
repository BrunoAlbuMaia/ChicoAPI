"""Consumo de IA."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request

from application.ai_key import AiKey
from application.controllers.usage_controller import UsageController
from application.schemas import MonthlyLimitRequest, UsageResponse

router = APIRouter(prefix="/v1/usage", tags=["Consumo"])


def get_controller(request: Request) -> UsageController:
    controller: UsageController = request.app.state.usage_controller
    return controller


@router.get("", summary="Quanto a chave de IA gastou neste mês")
async def current_month(
    controller: Annotated[UsageController, Depends(get_controller)], ai_key: AiKey
) -> UsageResponse:
    return await controller.current_month(ai_key)


@router.put("/limit", summary="Muda o limite de gasto por mês")
async def change_limit(
    body: MonthlyLimitRequest,
    controller: Annotated[UsageController, Depends(get_controller)],
    ai_key: AiKey,
) -> UsageResponse:
    return await controller.change_limit(body, ai_key)
