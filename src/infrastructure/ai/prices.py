"""Quanto cada modelo cobra, em dólar por milhão de unidades.

Conferidos em 29/12/2026, em https://developers.openai.com/api/docs/models.
Um modelo fora da lista funciona, mas o custo dele aparece como desconhecido.
"""

from decimal import Decimal

from domain.entities.ai_usage import UsageUnit

PRICES: dict[str, dict[UsageUnit, Decimal]] = {
    "gpt-6-luna": {
        UsageUnit.INPUT_TOKENS: Decimal("0.10"),
        UsageUnit.CACHED_INPUT_TOKENS: Decimal("0.01"),
        UsageUnit.OUTPUT_TOKENS: Decimal("0.50"),
    },
    "gpt-5.4-mini": {
        UsageUnit.INPUT_TOKENS: Decimal("0.75"),
        UsageUnit.CACHED_INPUT_TOKENS: Decimal("0.075"),
        UsageUnit.OUTPUT_TOKENS: Decimal("4.50"),
    },
}


def price_of(model: str, unit: UsageUnit) -> Decimal | None:
    return PRICES.get(model, {}).get(unit)
