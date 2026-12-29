import pytest

from domain.entities.language import Language
from infrastructure.translation.py3langid_detector import Py3LangidDetector


@pytest.fixture(scope="module")
def detector() -> Py3LangidDetector:
    return Py3LangidDetector()


@pytest.mark.parametrize(
    "text", ["Essa música não sai da minha cabeça", "ESTOU COM SAUDADE DE VOCÊ", "bora", "te amo"]
)
def test_portuguese(detector: Py3LangidDetector, text: str) -> None:
    assert detector.detect(text) is Language.PORTUGUESE


@pytest.mark.parametrize("text", ["You broke my heart", "I MISS YOU SO MUCH", "love", "thanks"])
def test_english(detector: Py3LangidDetector, text: str) -> None:
    assert detector.detect(text) is Language.ENGLISH
