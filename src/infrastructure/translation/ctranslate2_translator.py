import asyncio
import threading
from collections.abc import Sequence
from pathlib import Path

import ctranslate2
import sentencepiece

from domain.entities.language import Language
from domain.interfaces.translator import Translator
from infrastructure.translation.models import MODELS, TranslationModel

# Quantas alternativas o modelo compara antes de escolher. Mais do que isso só gasta tempo.
BEAM_SIZE = 4
MAX_BATCH_SIZE = 16

# Como o SentencePiece escreve o espaço.
SPACE_SYMBOL = "\u2581"


class MissingModelsError(Exception):
    """Os modelos ainda não foram baixados."""


class CTranslate2Translator(Translator):
    """Traduz no próprio computador, só com o processador.

    Cada sentido é carregado no primeiro uso: quem só traduz para o inglês não gasta
    memória com o outro.
    """

    def __init__(self, models_dir: Path, threads: int) -> None:
        if not all(model.is_installed(models_dir) for model in MODELS.values()):
            raise MissingModelsError
        self._models_dir = models_dir
        self._threads = threads
        self._engines: dict[tuple[Language, Language], _Engine] = {}
        self._lock = threading.Lock()

    async def translate(
        self, sentences: Sequence[str], source: Language, target: Language
    ) -> list[str]:
        if not sentences:
            return []
        # Em outra thread, para a API continuar atendendo enquanto o processador trabalha.
        return await asyncio.to_thread(self._translate, sentences, (source, target))

    def _translate(self, sentences: Sequence[str], pair: tuple[Language, Language]) -> list[str]:
        # Uma por vez: duas ao mesmo tempo disputariam os mesmos núcleos.
        with self._lock:
            if pair not in self._engines:
                self._engines[pair] = _Engine(MODELS[pair], self._models_dir, self._threads)
            return self._engines[pair].translate(sentences)


class _Engine:
    """Um modelo carregado."""

    def __init__(self, model: TranslationModel, models_dir: Path, threads: int) -> None:
        folder = models_dir / model.folder
        self._model = model
        self._tokenizer = sentencepiece.SentencePieceProcessor(
            model_file=str(folder / model.tokenizer)
        )
        self._translator = ctranslate2.Translator(
            str(folder), device="cpu", compute_type="int8", intra_threads=threads
        )

    def translate(self, sentences: Sequence[str]) -> list[str]:
        tokens = [
            [*self._model.prefix, *pieces, *self._model.suffix]
            for pieces in self._tokenizer.encode(list(sentences), out_type=str)
        ]
        results = self._translator.translate_batch(
            tokens, beam_size=BEAM_SIZE, max_batch_size=MAX_BATCH_SIZE
        )
        return [
            "".join(result.hypotheses[0]).replace(SPACE_SYMBOL, " ").strip() for result in results
        ]
