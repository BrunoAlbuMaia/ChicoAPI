import asyncio

import pytest

from domain.entities.ai_access import AiAccess
from domain.entities.language import Language
from domain.entities.translation import AiFailure, Engine, Translation
from domain.exceptions import TextTooLongError
from fakes import FakeAiTranslator, FakeDetector, FakeTranslator
from service.translate_text import TranslateText

PT, EN = Language.PORTUGUESE, Language.ENGLISH
ACCESS = AiAccess("sk-chave-de-teste", "gpt-6-luna")


def run(
    text: str,
    source: Language | None = None,
    target: Language | None = None,
    detected: Language = PT,
    translator: FakeTranslator | None = None,
    ai_translator: FakeAiTranslator | None = None,
    ai: AiAccess | None = None,
) -> Translation:
    service = TranslateText(
        translator or FakeTranslator(),
        ai_translator or FakeAiTranslator(),
        FakeDetector(detected),
        max_length=50,
    )
    return asyncio.run(service.execute(text, source, target, ai))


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


def test_the_ai_receives_whole_lines_and_keeps_the_layout() -> None:
    local, ai = FakeTranslator(), FakeAiTranslator()

    result = run("Oi! Tudo bem?\r\n\n123\nTchau\n", translator=local, ai_translator=ai, ai=ACCESS)

    assert result.text == "ia-en(Oi! Tudo bem?)\n\n123\nia-en(Tchau)\n"
    assert result.engine is Engine.AI
    assert result.warning is None
    assert ai.received == ["Oi! Tudo bem?", "Tchau"]
    assert ai.access == ACCESS
    assert local.received == []


def test_the_local_model_takes_over_when_the_ai_fails() -> None:
    ai = FakeAiTranslator(AiFailure.NO_CREDIT)

    result = run("oi", ai_translator=ai, ai=ACCESS)

    assert result == Translation("en(oi)", PT, EN, Engine.LOCAL, AiFailure.NO_CREDIT)


@pytest.mark.parametrize(("text", "ai"), [("oi", None), ("123", ACCESS)])
def test_does_not_spend_on_ai_without_need(text: str, ai: AiAccess | None) -> None:
    ai_translator = FakeAiTranslator()

    assert run(text, ai_translator=ai_translator, ai=ai).engine is Engine.LOCAL
    assert ai_translator.received == []


def test_the_key_does_not_show_up_by_accident() -> None:
    assert ACCESS.key not in repr(ACCESS)
