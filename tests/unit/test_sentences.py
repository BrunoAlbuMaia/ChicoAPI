import pytest

from service.sentences import MAX_SENTENCE_LENGTH, split_sentences


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        ("Adoro essa música", ["Adoro essa música"]),
        ("Oi! Tudo bem? Vamos ao show.", ["Oi!", "Tudo bem?", "Vamos ao show."]),
        ("O Sr. João canta bem. Eu não.", ["O Sr. João canta bem.", "Eu não."]),
        ("Custa 10.50 no site.com hoje", ["Custa 10.50 no site.com hoje"]),
        ("Sei lá... Talvez.", ["Sei lá...", "Talvez."]),
    ],
)
def test_splits_where_a_sentence_ends(line: str, expected: list[str]) -> None:
    assert split_sentences(line) == expected


@pytest.mark.parametrize("text", ["palavra " * 200, "uma parte, " * 100, "a" * 1000])
def test_long_sentences_are_cut_without_losing_anything(text: str) -> None:
    parts = split_sentences(text)

    assert all(0 < len(part) <= MAX_SENTENCE_LENGTH for part in parts)
    assert "".join(parts).replace(" ", "") == text.replace(" ", "")
