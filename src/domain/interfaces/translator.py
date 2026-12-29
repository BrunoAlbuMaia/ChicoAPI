from abc import ABC, abstractmethod
from collections.abc import Sequence

from domain.entities.language import Language


class Translator(ABC):
    """Quem traduz."""

    @abstractmethod
    async def translate(
        self, sentences: Sequence[str], source: Language, target: Language
    ) -> list[str]:
        """Traduz cada frase e devolve uma tradução para cada, na mesma ordem.

        Os dois idiomas são sempre diferentes.
        """
