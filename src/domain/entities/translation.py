from dataclasses import dataclass

from domain.entities.language import Language


@dataclass(frozen=True, slots=True)
class Translation:
    """Um texto já traduzido."""

    text: str
    source: Language
    target: Language
