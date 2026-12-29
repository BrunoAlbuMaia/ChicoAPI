from abc import ABC, abstractmethod
from collections.abc import Sequence

from domain.entities.ai_access import AiAccess
from domain.entities.language import Language


class AiTranslator(ABC):
    """Quem traduz com a IA da própria pessoa."""

    @abstractmethod
    async def translate(
        self, lines: Sequence[str], source: Language, target: Language, access: AiAccess
    ) -> list[str]:
        """Traduz cada linha, vendo o texto inteiro, e devolve uma tradução para cada.

        Se não conseguir, por qualquer motivo, levanta AiFailedError.
        """
