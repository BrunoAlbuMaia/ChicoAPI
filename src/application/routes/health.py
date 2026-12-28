"""Diz se a API está no ar."""

from fastapi import APIRouter

router = APIRouter(prefix="/health", tags=["Saúde"])


@router.get("/live", summary="A API está no ar?")
async def live() -> dict[str, str]:
    return {"status": "ok"}
