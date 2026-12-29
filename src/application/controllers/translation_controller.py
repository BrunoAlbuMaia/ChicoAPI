from application.schemas import TranslationRequest, TranslationResponse
from service.translate_text import TranslateText


class TranslationController:
    """Leva o pedido ao service e o resultado ao formato da API."""

    def __init__(self, translate_text: TranslateText) -> None:
        self._translate_text = translate_text

    async def translate(self, request: TranslationRequest) -> TranslationResponse:
        result = await self._translate_text.execute(request.text, request.source, request.target)
        return TranslationResponse(
            translation=result.text, source=result.source, target=result.target
        )
