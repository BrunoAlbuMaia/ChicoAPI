import asyncio
from datetime import UTC, datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

import pytest

from domain.entities.ai_access import hash_of
from domain.entities.ai_usage import FeatureUsage, UsageSummary
from domain.entities.translation import AiFailure
from domain.exceptions import AiFailedError
from domain.interfaces.usage_ledger import UsageLedger
from fakes import FakeLimitRepository, FakeUsageLedger
from infrastructure.database.usage_ledger import NoUsageLedger
from service.monthly_budget import MonthlyBudget

BRAZIL = ZoneInfo("America/Fortaleza")
KEY = "sk-chave-de-teste"


def ledger_with(*costs: str) -> FakeUsageLedger:
    features = tuple(FeatureUsage(f"f{i}", 1, Decimal(c), 0, {}) for i, c in enumerate(costs))
    return FakeUsageLedger(UsageSummary(datetime.now(UTC), datetime.now(UTC), features))


def create(ledger: UsageLedger, limits: FakeLimitRepository | None = None) -> MonthlyBudget:
    return MonthlyBudget(ledger, limits or FakeLimitRepository(), Decimal(1), BRAZIL)


@pytest.mark.parametrize(
    ("now", "since", "until"),
    [
        # Em UTC já é janeiro, mas no Brasil ainda é o último dia de dezembro.
        (datetime(2027, 1, 1, 2, 59, tzinfo=UTC), (2026, 12, 1), (2027, 1, 1)),
        (datetime(2027, 1, 1, 3, 0, tzinfo=UTC), (2027, 1, 1), (2027, 2, 1)),
        (datetime(2028, 2, 29, 15, 0, tzinfo=UTC), (2028, 2, 1), (2028, 3, 1)),
    ],
)
def test_the_month_goes_from_the_first_to_the_last_day_in_brazil(
    now: datetime, since: tuple[int, int, int], until: tuple[int, int, int]
) -> None:
    ledger = FakeUsageLedger()
    budget = MonthlyBudget(ledger, FakeLimitRepository(), Decimal(1), BRAZIL, lambda: now)

    asyncio.run(budget.show(KEY))

    [(key_hash, asked_since, asked_until)] = ledger.asked
    assert key_hash == hash_of(KEY)
    assert KEY not in key_hash
    assert asked_since == datetime(*since, tzinfo=BRAZIL)
    assert asked_until == datetime(*until, tzinfo=BRAZIL)


@pytest.mark.parametrize(
    ("costs", "allowed"), [((), True), (("0.5", "0.4999"), True), (("0.5", "0.5"), False)]
)
def test_sums_every_feature_and_stops_at_the_limit(costs: tuple[str, ...], allowed: bool) -> None:
    budget = create(ledger_with(*costs))

    if allowed:
        asyncio.run(budget.check(hash_of(KEY)))
    else:
        with pytest.raises(AiFailedError) as failed:
            asyncio.run(budget.check(hash_of(KEY)))
        assert failed.value.reason is AiFailure.LIMIT_REACHED


def test_a_new_limit_is_valid_right_away_and_only_for_that_key() -> None:
    limits = FakeLimitRepository()
    budget = create(ledger_with("1.50"), limits)

    usage = asyncio.run(budget.change_limit(KEY, Decimal(2)))

    assert (usage.limit_usd, usage.remaining_usd) == (Decimal(2), Decimal("0.50"))
    asyncio.run(budget.check(hash_of(KEY)))
    with pytest.raises(AiFailedError):
        asyncio.run(budget.check(hash_of("sk-outra")))


def test_a_limit_below_the_spending_leaves_nothing() -> None:
    usage = asyncio.run(create(ledger_with("3")).change_limit(KEY, Decimal(2)))

    assert usage.limit_reached
    assert usage.remaining_usd == 0


def test_without_knowing_the_spending_the_ai_is_not_used() -> None:
    with pytest.raises(AiFailedError) as failed:
        asyncio.run(create(NoUsageLedger()).check(hash_of(KEY)))

    assert failed.value.reason is AiFailure.USAGE_UNAVAILABLE
