import asyncio

import pytest

from domain.entities.language import Language
from domain.entities.translation import Translation
from domain.exceptions import TextTooLongError
from fakes import FakeDetector, FakeTranslator
from service.translate_text import TranslateText

PT, EN = Language.PORTUGUESE, Language.ENGLISH


def run(
    text: str,
    source: Language | None = None,
    target: Language | None = None,
    detected: Language = PT,
    translator: FakeTranslator | None = None,
) -> Translation:
    service = TranslateText(translator or FakeTranslator(), FakeDetector(detected), max_length=50)
    return asyncio.run(service.execute(text, source, target))


@pytest.mark.parametrize(("detected", "target"), [(PT, EN), (EN, PT)])
def test_translates_to_the_other_language(detected: Language, target: Language) -> None:
    assert run("oi", detected=detected) == Translation(f"{target}(oi)", detected, target)


def test_the_informed_language_wins_over_the_detected_one() -> None:
    assert run("chat", source=EN, detected=PT).target is PT


def test_keeps_the_lines_as_they_were() -> None:
    assert run("Oi! Tudo bem?\r\n\nTchau\n").text == "en(Oi!) en(Tudo bem?)\n\nen(Tchau)\n"


def test_does_not_translate_what_has_no_words() -> None:
    translator = FakeTranslator()

    assert run("123\n🎵\nrefrão", translator=translator).text == "123\n🎵\nen(refrão)"
    assert translator.received == ["refrão"]


def test_same_language_returns_the_text_untouched() -> None:
    translator = FakeTranslator()

    assert run("  oi  ", target=PT, translator=translator).text == "  oi  "
    assert translator.received == []


def test_refuses_a_text_that_is_too_long() -> None:
    assert run("a" * 50).text
    with pytest.raises(TextTooLongError):
        run("a" * 51)
