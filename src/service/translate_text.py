from domain.entities.language import Language
from domain.entities.translation import Translation
from domain.exceptions import TextTooLongError
from domain.interfaces.language_detector import LanguageDetector
from domain.interfaces.translator import Translator
from service.sentences import split_sentences


class TranslateText:
    """Traduz um texto inteiro, mantendo as linhas como estavam."""

    def __init__(self, translator: Translator, detector: LanguageDetector, max_length: int) -> None:
        self._translator = translator
        self._detector = detector
        self._max_length = max_length

    async def execute(
        self, text: str, source: Language | None = None, target: Language | None = None
    ) -> Translation:
        """Sem `source`, descobre o idioma. Sem `target`, traduz para o outro."""
        if len(text) > self._max_length:
            raise TextTooLongError

        source = source or self._detector.detect(text)
        target = target or source.other
        if source is target:
            return Translation(text, source, target)

        lines = [self._split(line) for line in text.replace("\r\n", "\n").split("\n")]
        # Uma chamada só para o texto inteiro, porque traduzir em lote é mais rápido.
        sentences = [sentence for line in lines for sentence in line if _has_words(sentence)]
        translated = iter(await self._translator.translate(sentences, source, target))

        result = "\n".join(
            " ".join(next(translated) if _has_words(sentence) else sentence for sentence in line)
            for line in lines
        )
        return Translation(result, source, target)

    @staticmethod
    def _split(line: str) -> list[str]:
        return split_sentences(line) if line.strip() else [""]


def _has_words(sentence: str) -> bool:
    """Números, emojis e pontuação sozinhos ficam como estão. O modelo inventaria algo."""
    return any(character.isalpha() for character in sentence)
