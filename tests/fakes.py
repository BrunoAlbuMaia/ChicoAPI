from collections.abc import Sequence

from domain.entities.ai_access import AiAccess
from domain.entities.language import Language
from domain.entities.translation import AiFailure
from domain.exceptions import AiFailedError
from domain.interfaces.ai_translator import AiTranslator
from domain.interfaces.language_detector import LanguageDetector
from domain.interfaces.translator import Translator


class FakeTranslator(Translator):
    """Marca a frase em vez de traduzir e guarda o que recebeu."""

    def __init__(self) -> None:
        self.received: list[str] = []

    async def translate(
        self, sentences: Sequence[str], source: Language, target: Language
    ) -> list[str]:
        self.received.extend(sentences)
        return [f"{target}({sentence})" for sentence in sentences]


class FakeAiTranslator(AiTranslator):
    """Marca a linha como traduzida pela IA, ou falha pelo motivo pedido."""

    def __init__(self, failure: AiFailure | None = None) -> None:
        self.failure = failure
        self.received: list[str] = []
        self.access: AiAccess | None = None

    async def translate(
        self, lines: Sequence[str], source: Language, target: Language, access: AiAccess
    ) -> list[str]:
        self.received.extend(lines)
        self.access = access
        if self.failure:
            raise AiFailedError(self.failure)
        return [f"ia-{target}({line})" for line in lines]


class FakeDetector(LanguageDetector):
    def __init__(self, language: Language = Language.PORTUGUESE) -> None:
        self.language = language

    def detect(self, text: str) -> Language:
        return self.language
