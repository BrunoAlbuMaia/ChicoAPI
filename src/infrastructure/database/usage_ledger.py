"""O consumo de IA no PostgreSQL."""

import asyncio
from collections import defaultdict
from datetime import datetime
from decimal import Decimal

import structlog
from sqlalchemy import func, insert, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncEngine

from domain.entities.ai_usage import AiCallStatus, AiUsage, FeatureUsage, UsageSummary
from domain.exceptions import UsageUnavailableError
from domain.interfaces.usage_ledger import UsageLedger
from infrastructure.database.tables import call_items, calls

# Um banco lento não pode segurar a tradução.
TIMEOUT_SECONDS = 3

DATABASE_ERRORS = (SQLAlchemyError, OSError, TimeoutError)

log = structlog.get_logger()


class PostgresUsageLedger(UsageLedger):
    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    async def record(self, usage: AiUsage) -> None:
        try:
            async with asyncio.timeout(TIMEOUT_SECONDS), self._engine.begin() as connection:
                await connection.execute(
                    insert(calls).values(
                        id=usage.id,
                        created_at=usage.created_at,
                        key_hash=usage.key_hash,
                        request_id=usage.request_id,
                        feature=usage.feature,
                        provider=usage.provider,
                        model=usage.model,
                        status=usage.status,
                        error_code=usage.error_code,
                        duration_ms=usage.duration_ms,
                        cost_usd=usage.cost_usd,
                    )
                )
                if usage.items:
                    await connection.execute(
                        insert(call_items),
                        [
                            {
                                "call_id": usage.id,
                                "unit": item.unit,
                                "quantity": item.quantity,
                                "price_per_million": item.price_per_million,
                                "cost_usd": item.cost_usd,
                            }
                            for item in usage.items
                        ],
                    )
        except DATABASE_ERRORS as error:
            log.error("usage_not_recorded", usage_id=usage.id, error_type=type(error).__name__)

    async def summarize(self, key_hash: str, since: datetime, until: datetime) -> UsageSummary:
        in_period = (
            calls.c.key_hash == key_hash,
            calls.c.created_at >= since,
            calls.c.created_at < until,
        )
        without_cost = calls.c.cost_usd.is_(None) & (calls.c.status != AiCallStatus.FAILED)
        totals = (
            select(
                calls.c.feature,
                func.count().label("total"),
                func.coalesce(func.sum(calls.c.cost_usd), 0).label("cost_usd"),
                func.count().filter(without_cost).label("without_cost"),
            )
            .where(*in_period)
            .group_by(calls.c.feature)
            .order_by(calls.c.feature)
        )
        units = (
            select(
                calls.c.feature,
                call_items.c.unit,
                func.sum(call_items.c.quantity).label("quantity"),
            )
            .join_from(calls, call_items)
            .where(*in_period)
            .group_by(calls.c.feature, call_items.c.unit)
        )
        try:
            async with asyncio.timeout(TIMEOUT_SECONDS), self._engine.connect() as connection:
                total_rows = (await connection.execute(totals)).all()
                unit_rows = (await connection.execute(units)).all()
        except DATABASE_ERRORS as error:
            log.error("usage_not_read", error_type=type(error).__name__)
            raise UsageUnavailableError from None

        quantities: defaultdict[str, dict[str, Decimal]] = defaultdict(dict)
        for row in unit_rows:
            quantities[row.feature][row.unit] = row.quantity
        return UsageSummary(
            since,
            until,
            tuple(
                FeatureUsage(
                    feature=row.feature,
                    calls=row.total,
                    cost_usd=Decimal(row.cost_usd),
                    calls_without_cost=row.without_cost,
                    quantities=quantities[row.feature],
                )
                for row in total_rows
            ),
        )


class NoUsageLedger(UsageLedger):
    """Sem banco configurado, a API traduz igual, só não guarda o consumo."""

    async def record(self, usage: AiUsage) -> None:
        return

    async def summarize(self, key_hash: str, since: datetime, until: datetime) -> UsageSummary:
        raise UsageUnavailableError
