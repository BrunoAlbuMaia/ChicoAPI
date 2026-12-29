from collections.abc import Sequence

from domain.entities.language import Language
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


class FakeDetector(LanguageDetector):
    def __init__(self, language: Language = Language.PORTUGUESE) -> None:
        self.language = language

    def detect(self, text: str) -> Language:
        return self.language
