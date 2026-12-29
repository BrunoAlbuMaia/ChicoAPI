from abc import ABC, abstractmethod

from domain.entities.language import Language


class LanguageDetector(ABC):
    """Quem descobre em que idioma um texto está."""

    @abstractmethod
    def detect(self, text: str) -> Language:
        """Sempre escolhe um idioma. Na dúvida, português."""
