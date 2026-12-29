from abc import ABC, abstractmethod
from decimal import Decimal


class LimitRepository(ABC):
    """Onde fica o limite mensal que cada pessoa escolheu.

    Se o banco não responder, os dois métodos levantam UsageUnavailableError.
    """

    @abstractmethod
    async def get(self, key_hash: str) -> Decimal | None:
        """Vazio para quem nunca escolheu."""

    @abstractmethod
    async def save(self, key_hash: str, limit_usd: Decimal) -> None: ...
