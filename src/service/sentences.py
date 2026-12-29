"""Separa um texto em frases, porque o modelo traduz uma por vez."""

import re

# Os modelos perdem o fio em frases muito longas.
MAX_SENTENCE_LENGTH = 400

# Um ponto depois destas não termina a frase.
ABBREVIATIONS = ("Sr.", "Sra.", "Dr.", "Dra.", "Mr.", "Mrs.", "Ms.", "St.", "etc.", "ex.")

_SENTENCE_END = re.compile(r"(?<=[.!?…])\s+")


def split_sentences(line: str) -> list[str]:
    """Separa uma linha em frases. Juntá-las com um espaço refaz a linha."""
    sentences: list[str] = []
    for piece in _SENTENCE_END.split(line.strip()):
        if sentences and sentences[-1].endswith(ABBREVIATIONS):
            sentences[-1] += f" {piece}"
        else:
            sentences.append(piece)

    return [part for sentence in sentences for part in _shorten(sentence)]


def _shorten(sentence: str) -> list[str]:
    """Corta uma frase longa demais, de preferência depois de uma vírgula."""
    parts: list[str] = []
    while len(sentence) > MAX_SENTENCE_LENGTH:
        window = sentence[:MAX_SENTENCE_LENGTH]
        cut = max(window.rfind(", ") + 1, window.rfind("; ") + 1) or window.rfind(" ")
        # Sem nenhum espaço, não há lugar bom: corta no limite.
        if cut <= 0:
            cut = MAX_SENTENCE_LENGTH
        parts.append(sentence[:cut].rstrip())
        sentence = sentence[cut:].lstrip()
    return [*parts, sentence] if sentence else parts
