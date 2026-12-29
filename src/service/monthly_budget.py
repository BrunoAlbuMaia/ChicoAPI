from collections.abc import Callable
from datetime import UTC, datetime, tzinfo
from decimal import Decimal

from domain.entities.ai_access import hash_of
from domain.entities.ai_usage import MonthlyUsage
from domain.entities.translation import AiFailure
from domain.exceptions import AiFailedError, UsageUnavailableError
from domain.interfaces.limit_repository import LimitRepository
from domain.interfaces.spending_guard import SpendingGuard
from domain.interfaces.usage_ledger import UsageLedger


def _now() -> datetime:
    return datetime.now(UTC)


class MonthlyBudget(SpendingGuard):
    """O consumo e o limite de cada chave de IA, do primeiro ao último dia do mês."""

    def __init__(
        self,
        ledger: UsageLedger,
        limits: LimitRepository,
        default_limit_usd: Decimal,
        time_zone: tzinfo,
        now: Callable[[], datetime] = _now,
    ) -> None:
        self._ledger = ledger
        self._limits = limits
        self._default_limit_usd = default_limit_usd
        self._time_zone = time_zone
        self._now = now

    async def show(self, ai_key: str) -> MonthlyUsage:
        return await self._read(hash_of(ai_key))

    async def change_limit(self, ai_key: str, limit_usd: Decimal) -> MonthlyUsage:
        """Vale na hora, inclusive para o mês em andamento."""
        await self._limits.save(hash_of(ai_key), limit_usd)
        return await self.show(ai_key)

    async def check(self, key_hash: str) -> None:
        try:
            usage = await self._read(key_hash)
        except UsageUnavailableError:
            raise AiFailedError(AiFailure.USAGE_UNAVAILABLE) from None
        if usage.limit_reached:
            raise AiFailedError(AiFailure.LIMIT_REACHED)

    async def _read(self, key_hash: str) -> MonthlyUsage:
        since, until = self._current_month()
        summary = await self._ledger.summarize(key_hash, since, until)
        limit = await self._limits.get(key_hash)
        return MonthlyUsage(summary, self._default_limit_usd if limit is None else limit)

    def _current_month(self) -> tuple[datetime, datetime]:
        """Do dia 1º, à meia-noite, até o dia 1º seguinte, que já não conta."""
        today = self._now().astimezone(self._time_zone)
        since = today.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        until = since.replace(year=since.year + since.month // 12, month=since.month % 12 + 1)
        return since, until


class NoBudget(SpendingGuard):
    """Sem banco, não há consumo anotado nem limite."""

    async def check(self, key_hash: str) -> None:
        return
