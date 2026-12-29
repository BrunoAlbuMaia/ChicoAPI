"""Traduz de verdade. Só roda onde os modelos foram baixados, e por isso não roda no GitHub."""

import asyncio

import pytest

from domain.entities.language import Language
from fakes import FakeAiTranslator
from infrastructure.translation.ctranslate2_translator import CTranslate2Translator
from infrastructure.translation.models import MODELS
from infrastructure.translation.py3langid_detector import Py3LangidDetector
from service.translate_text import TranslateText
from settings import Settings

MODELS_DIR = Settings(_env_file=None).models_dir

pytestmark = pytest.mark.skipif(
    not all(model.is_installed(MODELS_DIR) for model in MODELS.values()),
    reason="Os modelos de tradução não foram baixados",
)


@pytest.fixture(scope="module")
def translate_text() -> TranslateText:
    return TranslateText(
        CTranslate2Translator(MODELS_DIR, threads=4), FakeAiTranslator(), Py3LangidDetector(), 5000
    )


@pytest.mark.parametrize(
    ("text", "expected", "target"),
    [
        ("Estou com fome.", "I'm hungry.", Language.ENGLISH),
        ("Meu coração está partido.", "My heart is broken.", Language.ENGLISH),
        ("Ela canta muito bem.\n\n🎵", "She sings very well.\n\n🎵", Language.ENGLISH),
        # Português do Brasil. No de Portugal, seria "Partiste-me o coração".
        ("You broke my heart.", "Você partiu meu coração.", Language.PORTUGUESE),
    ],
)
def test_translates(
    translate_text: TranslateText, text: str, expected: str, target: Language
) -> None:
    result = asyncio.run(translate_text.execute(text))

    assert result.text == expected
    assert result.target is target
