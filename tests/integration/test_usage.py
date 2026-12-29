from datetime import UTC, datetime
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from domain.entities.ai_usage import FeatureUsage, UsageSummary
from domain.interfaces.usage_ledger import UsageLedger
from fakes import FakeUsageLedger, fake_services
from infrastructure.database.usage_ledger import NoUsageLedger
from main import create_app
from settings import Settings

HEADERS = {"X-AI-Key": "sk-chave-de-teste"}
SUMMARY = UsageSummary(
    datetime(2026, 12, 1, tzinfo=UTC),
    datetime(2027, 1, 1, tzinfo=UTC),
    (
        FeatureUsage("chat", 1, Decimal("0.5"), 1, {"input_tokens": Decimal(10)}),
        FeatureUsage("translation", 2, Decimal("0.0000110000"), 0, {"output_tokens": Decimal(3)}),
    ),
)


def create_client(ledger: UsageLedger) -> TestClient:
    app = create_app(Settings(_env_file=None), fake_services(20, ledger))
    return TestClient(app, base_url="http://127.0.0.1:8000")


def test_shows_the_total_and_each_feature() -> None:
    response = create_client(FakeUsageLedger(SUMMARY)).get("/v1/usage", headers=HEADERS)

    assert response.status_code == 200
    body = response.json()
    assert (body["calls"], body["cost_usd"], body["calls_without_cost"]) == (3, 0.500011, 1)
    assert (body["limit_usd"], body["limit_reached"]) == (1.0, False)
    assert body["remaining_usd"] == 0.499989
    assert body["features"][1] == {
        "feature": "translation",
        "calls": 2,
        "cost_usd": 0.000011,
        "calls_without_cost": 0,
        "quantities": {"output_tokens": 3.0},
    }


@pytest.mark.parametrize(
    ("ledger", "headers", "status", "code"),
    [
        (FakeUsageLedger(), {}, 422, "invalid_request"),
        (NoUsageLedger(), HEADERS, 503, "usage_unavailable"),
    ],
)
def test_explains_when_there_is_nothing_to_show(
    ledger: UsageLedger, headers: dict[str, str], status: int, code: str
) -> None:
    response = create_client(ledger).get("/v1/usage", headers=headers)

    assert response.status_code == status
    assert response.json()["code"] == code


def test_changes_the_limit_and_answers_with_the_month_updated() -> None:
    client = create_client(FakeUsageLedger(SUMMARY))

    changed = client.put("/v1/usage/limit", headers=HEADERS, json={"limit_usd": 0.25})

    assert changed.status_code == 200
    assert (changed.json()["limit_usd"], changed.json()["limit_reached"]) == (0.25, True)
    assert client.get("/v1/usage", headers=HEADERS).json()["limit_usd"] == 0.25


@pytest.mark.parametrize("limit", [0, -1, 1000.01, 1.005, "abc", None])
def test_refuses_a_limit_that_makes_no_sense(limit: object) -> None:
    response = create_client(FakeUsageLedger()).put(
        "/v1/usage/limit", headers=HEADERS, json={"limit_usd": limit}
    )

    assert response.status_code == 422
    assert response.json()["code"] == "invalid_request"
