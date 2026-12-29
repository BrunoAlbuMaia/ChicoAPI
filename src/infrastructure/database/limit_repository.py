"""O limite mensal de cada chave, no PostgreSQL."""

import asyncio
from decimal import Decimal

import structlog
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncEngine

from domain.exceptions import UsageUnavailableError
from domain.interfaces.limit_repository import LimitRepository
from infrastructure.database.tables import monthly_limits
from infrastructure.database.usage_ledger import DATABASE_ERRORS, TIMEOUT_SECONDS

log = structlog.get_logger()


class PostgresLimitRepository(LimitRepository):
    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    async def get(self, key_hash: str) -> Decimal | None:
        query = select(monthly_limits.c.limit_usd).where(monthly_limits.c.key_hash == key_hash)
        try:
            async with asyncio.timeout(TIMEOUT_SECONDS), self._engine.connect() as connection:
                limit: Decimal | None = await connection.scalar(query)
                return limit
        except DATABASE_ERRORS as error:
            log.error("limit_not_read", error_type=type(error).__name__)
            raise UsageUnavailableError from None

    async def save(self, key_hash: str, limit_usd: Decimal) -> None:
        # Uma instrução só: dois computadores mudando juntos não criam duas linhas.
        command = (
            insert(monthly_limits)
            .values(key_hash=key_hash, limit_usd=limit_usd)
            .on_conflict_do_update(
                index_elements=[monthly_limits.c.key_hash],
                set_={"limit_usd": limit_usd, "updated_at": func.now()},
            )
        )
        try:
            async with asyncio.timeout(TIMEOUT_SECONDS), self._engine.begin() as connection:
                await connection.execute(command)
        except DATABASE_ERRORS as error:
            log.error("limit_not_saved", error_type=type(error).__name__)
            raise UsageUnavailableError from None


class NoLimitRepository(LimitRepository):
    """Sem banco configurado, não há onde guardar."""

    async def get(self, key_hash: str) -> Decimal | None:
        raise UsageUnavailableError

    async def save(self, key_hash: str, limit_usd: Decimal) -> None:
        raise UsageUnavailableError
