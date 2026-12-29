"""O que cada chamada de IA gastou. Nunca tem o texto da pessoa nem a chave."""

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from enum import StrEnum


class AiFeature(StrEnum):
    """Para que a IA foi usada. Uma novidade entra aqui, sem mudar o banco."""

    TRANSLATION = "translation"


class AiCallStatus(StrEnum):
    COMPLETED = "completed"
    FAILED = "failed"
    # A resposta não chegou a tempo. O provedor pode ter cobrado, mas não sabemos quanto.
    TIMED_OUT = "timed_out"


class UsageUnit(StrEnum):
    """O que o provedor cobra. Áudio, imagem e o que mais vier entram aqui, sem mudar o banco."""

    INPUT_TOKENS = "input_tokens"
    CACHED_INPUT_TOKENS = "cached_input_tokens"
    OUTPUT_TOKENS = "output_tokens"


@dataclass(frozen=True, slots=True)
class UsageItem:
    """Uma parte da conta. O preço fica junto: se ele mudar, o passado continua certo."""

    unit: UsageUnit
    quantity: Decimal
    # Em dólar, por milhão de unidades. Vazio quando o modelo não tem preço cadastrado.
    price_per_million: Decimal | None

    @property
    def cost_usd(self) -> Decimal | None:
        if self.price_per_million is None:
            return None
        return self.quantity * self.price_per_million / 1_000_000


@dataclass(frozen=True, slots=True)
class AiUsage:
    """Uma chamada de IA e tudo o que ela gastou."""

    # De quem é o gasto. A chave em si nunca vem para cá.
    key_hash: str
    feature: AiFeature
    provider: str
    model: str
    status: AiCallStatus
    created_at: datetime
    duration_ms: int
    items: tuple[UsageItem, ...] = ()
    # O pedido que originou a chamada. Um só pedido pode chamar a IA várias vezes.
    request_id: uuid.UUID | None = None
    error_code: str | None = None
    id: uuid.UUID = field(default_factory=uuid.uuid4)

    @property
    def cost_usd(self) -> Decimal | None:
        """Vazio quando falta algum preço: um total pela metade enganaria."""
        costs = [item.cost_usd for item in self.items]
        if not costs or None in costs:
            return None
        return sum((cost for cost in costs if cost is not None), Decimal(0))


@dataclass(frozen=True, slots=True)
class FeatureUsage:
    """O consumo de uma função no período."""

    feature: str
    calls: int
    cost_usd: Decimal
    # Quantas chamadas podem ter custado algo que não sabemos calcular.
    calls_without_cost: int
    quantities: dict[str, Decimal]


@dataclass(frozen=True, slots=True)
class UsageSummary:
    since: datetime
    until: datetime
    features: tuple[FeatureUsage, ...]

    @property
    def cost_usd(self) -> Decimal:
        return sum((feature.cost_usd for feature in self.features), Decimal(0))


@dataclass(frozen=True, slots=True)
class MonthlyUsage:
    """O consumo do mês e o limite que vale para ele."""

    summary: UsageSummary
    limit_usd: Decimal

    @property
    def remaining_usd(self) -> Decimal:
        return max(self.limit_usd - self.summary.cost_usd, Decimal(0))

    @property
    def limit_reached(self) -> bool:
        return self.summary.cost_usd >= self.limit_usd
