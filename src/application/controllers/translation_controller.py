from application.schemas import TranslationRequest, TranslationResponse
from domain.entities.ai_access import AiAccess
from service.translate_text import TranslateText


class TranslationController:
    """Leva o pedido ao service e o resultado ao formato da API."""

    def __init__(self, translate_text: TranslateText) -> None:
        self._translate_text = translate_text

    async def translate(
        self, request: TranslationRequest, ai_key: str | None
    ) -> TranslationResponse:
        ai = AiAccess(ai_key, request.model) if ai_key else None
        result = await self._translate_text.execute(
            request.text, request.source, request.target, ai
        )
        return TranslationResponse(
            translation=result.text,
            source=result.source,
            target=result.target,
            engine=result.engine,
            warning=result.warning,
        )
