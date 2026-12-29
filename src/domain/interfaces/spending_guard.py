from abc import ABC, abstractmethod


class SpendingGuard(ABC):
    """Quem decide se ainda se pode gastar com IA. É consultado antes de toda chamada."""

    @abstractmethod
    async def check(self, key_hash: str) -> None:
        """Se não puder, levanta AiFailedError."""
