from domain.entities.ai_access import AiAccess
from domain.entities.language import Language
from domain.entities.translation import AiFailure, Engine, Translation
from domain.exceptions import AiFailedError, TextTooLongError
from domain.interfaces.ai_translator import AiTranslator
from domain.interfaces.language_detector import LanguageDetector
from domain.interfaces.translator import Translator
from service.sentences import split_sentences


class TranslateText:
    """Traduz um texto inteiro, mantendo as linhas como estavam."""

    def __init__(
        self,
        translator: Translator,
        ai_translator: AiTranslator,
        detector: LanguageDetector,
        max_length: int,
    ) -> None:
        self._translator = translator
        self._ai_translator = ai_translator
        self._detector = detector
        self._max_length = max_length

    async def execute(
        self,
        text: str,
        source: Language | None = None,
        target: Language | None = None,
        ai: AiAccess | None = None,
    ) -> Translation:
        """Sem `source`, descobre o idioma. Sem `target`, traduz para o outro.

        Com `ai`, quem traduz é a IA. Se ela falhar, o modelo local traduz e o aviso diz por quê.
        """
        if len(text) > self._max_length:
            raise TextTooLongError

        source = source or self._detector.detect(text)
        target = target or source.other
        if source is target:
            return Translation(text, source, target)

        lines = text.replace("\r\n", "\n").split("\n")
        warning: AiFailure | None = None
        if ai and _has_words(text):
            try:
                result = await self._with_ai(lines, source, target, ai)
                return Translation(result, source, target, Engine.AI)
            except AiFailedError as error:
                warning = error.reason

        result = await self._locally(lines, source, target)
        return Translation(result, source, target, Engine.LOCAL, warning)

    async def _with_ai(
        self, lines: list[str], source: Language, target: Language, ai: AiAccess
    ) -> str:
        """A IA recebe as linhas inteiras: o contexto ajuda a escolher as palavras."""
        written = [line.strip() for line in lines if _has_words(line)]
        translated = iter(await self._ai_translator.translate(written, source, target, ai))
        return "\n".join(next(translated) if _has_words(line) else line.strip() for line in lines)

    async def _locally(self, text_lines: list[str], source: Language, target: Language) -> str:
        lines = [self._split(line) for line in text_lines]
        # Uma chamada só para o texto inteiro, porque traduzir em lote é mais rápido.
        sentences = [sentence for line in lines for sentence in line if _has_words(sentence)]
        translated = iter(await self._translator.translate(sentences, source, target))

        return "\n".join(
            " ".join(next(translated) if _has_words(sentence) else sentence for sentence in line)
            for line in lines
        )

    @staticmethod
    def _split(line: str) -> list[str]:
        return split_sentences(line) if line.strip() else [""]


def _has_words(sentence: str) -> bool:
    """Números, emojis e pontuação sozinhos ficam como estão. O modelo inventaria algo."""
    return any(character.isalpha() for character in sentence)
