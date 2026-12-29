from abc import ABC, abstractmethod
from datetime import datetime

from domain.entities.ai_usage import AiUsage, UsageSummary


class UsageLedger(ABC):
    """Onde fica anotado o que cada chamada de IA gastou."""

    @abstractmethod
    async def record(self, usage: AiUsage) -> None:
        """Nunca falha: perder uma anotação é melhor do que perder a resposta da pessoa."""

    @abstractmethod
    async def summarize(self, key_hash: str, since: datetime, until: datetime) -> UsageSummary:
        """Soma o consumo de uma chave, de `since` até antes de `until`.

        Se não der para consultar, levanta UsageUnavailableError.
        """
