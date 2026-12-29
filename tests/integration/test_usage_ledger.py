"""O consumo em um PostgreSQL de verdade, em contêiner. Precisa do Docker ligado."""

import asyncio
import os
from collections.abc import Awaitable, Callable, Iterator
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path

import docker
import pytest
from alembic import command
from alembic.config import Config
from docker.errors import DockerException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import create_async_engine
from structlog.testing import capture_logs
from testcontainers.community.postgres import PostgresContainer

from domain.entities.ai_usage import AiCallStatus, AiFeature, AiUsage, UsageItem, UsageUnit
from domain.exceptions import UsageUnavailableError
from infrastructure.database.limit_repository import PostgresLimitRepository
from infrastructure.database.tables import call_items, monthly_limits
from infrastructure.database.usage_ledger import PostgresUsageLedger

SINCE = datetime(2026, 12, 1, tzinfo=UTC)
UNTIL = datetime(2027, 1, 1, tzinfo=UTC)
ALEMBIC = Config(Path(__file__).parents[2] / "alembic.ini")


def docker_is_on() -> bool:
    try:
        docker.from_env().ping()
    except DockerException:
        return False
    return True


# No GitHub, a falta do Docker é uma falha, e não um motivo para pular.
pytestmark = pytest.mark.skipif(
    "CI" not in os.environ and not docker_is_on(), reason="O Docker está desligado"
)


@pytest.fixture(scope="module")
def database_url() -> Iterator[str]:
    with (
        PostgresContainer("postgres:17-alpine", driver="asyncpg") as postgres,
        pytest.MonkeyPatch.context() as environment,
    ):
        url = postgres.get_connection_url()
        environment.setenv("CHICO_DATABASE_URL", url)
        command.upgrade(ALEMBIC, "head")
        yield url


def run[T](url: str, action: Callable[[PostgresUsageLedger], Awaitable[T]]) -> T:
    async def with_engine() -> T:
        engine = create_async_engine(url)
        try:
            return await action(PostgresUsageLedger(engine))
        finally:
            await engine.dispose()

    return asyncio.run(with_engine())


def usage(
    key_hash: str,
    created_at: datetime = SINCE,
    status: AiCallStatus = AiCallStatus.COMPLETED,
    price: str | None = "0.10",
) -> AiUsage:
    item = UsageItem(UsageUnit.INPUT_TOKENS, Decimal(7), None if price is None else Decimal(price))
    items = (item,) if status is AiCallStatus.COMPLETED else ()
    return AiUsage(
        key_hash,
        AiFeature.TRANSLATION,
        "openai",
        "m",
        status,
        created_at,
        duration_ms=5,
        items=items,
    )


def test_the_migrations_create_exactly_the_tables_in_the_code(database_url: str) -> None:
    command.check(ALEMBIC)


def test_sums_only_that_key_and_that_period(database_url: str) -> None:
    async def scenario(ledger: PostgresUsageLedger) -> None:
        for entry in (
            usage("a"),
            usage("a", UNTIL - timedelta(microseconds=1)),
            usage("a", price=None),
            usage("a", status=AiCallStatus.TIMED_OUT),
            usage("a", status=AiCallStatus.FAILED),
            usage("a", UNTIL),
            usage("a", SINCE - timedelta(microseconds=1)),
            usage("b"),
        ):
            await ledger.record(entry)

        [feature] = (await ledger.summarize("a", SINCE, UNTIL)).features

        assert feature.feature == "translation"
        assert feature.calls == 5
        assert feature.cost_usd == Decimal("0.0000014")
        # A do modelo sem preço e a que não respondeu a tempo. A que falhou não custou nada.
        assert feature.calls_without_cost == 2
        assert feature.quantities == {"input_tokens": Decimal(21)}
        assert (await ledger.summarize("ninguém", SINCE, UNTIL)).features == ()

    run(database_url, scenario)


def test_simultaneous_calls_are_all_recorded(database_url: str) -> None:
    async def scenario(ledger: PostgresUsageLedger) -> None:
        await asyncio.gather(*(ledger.record(usage("muitas")) for _ in range(20)))

        [feature] = (await ledger.summarize("muitas", SINCE, UNTIL)).features
        assert feature.calls == 20

    run(database_url, scenario)


def test_a_repeated_record_leaves_nothing_half_done(database_url: str) -> None:
    async def count_items() -> int:
        engine = create_async_engine(database_url)
        async with engine.connect() as connection:
            total = await connection.scalar(select(func.count()).select_from(call_items))
        await engine.dispose()
        return total or 0

    entry = usage("repetida")
    run(database_url, lambda ledger: ledger.record(entry))
    before = asyncio.run(count_items())
    with capture_logs() as logs:
        run(database_url, lambda ledger: ledger.record(entry))

    assert logs[0]["event"] == "usage_not_recorded"
    assert asyncio.run(count_items()) == before


def test_without_the_database_only_the_query_fails() -> None:
    url = "postgresql+asyncpg://chico:segredo@127.0.0.1:1/chico"

    with capture_logs() as logs:
        run(url, lambda ledger: ledger.record(usage("a")))
        with pytest.raises(UsageUnavailableError):
            run(url, lambda ledger: ledger.summarize("a", SINCE, UNTIL))

    assert "segredo" not in str(logs)


def test_simultaneous_changes_keep_a_single_limit_per_key(database_url: str) -> None:
    async def scenario() -> None:
        engine = create_async_engine(database_url)
        limits = PostgresLimitRepository(engine)
        assert await limits.get("a") is None

        await asyncio.gather(*(limits.save("a", Decimal(n)) for n in range(1, 9)))
        await limits.save("a", Decimal("2.50"))
        await limits.save("b", Decimal(9))

        assert await limits.get("a") == Decimal("2.50")
        async with engine.connect() as connection:
            rows = select(func.count()).where(monthly_limits.c.key_hash == "a")
            assert await connection.scalar(rows) == 1
        await engine.dispose()

    asyncio.run(scenario())
