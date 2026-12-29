from dataclasses import dataclass
from enum import StrEnum

from domain.entities.language import Language


class Engine(StrEnum):
    """Quem fez a tradução."""

    LOCAL = "local"
    AI = "ai"


class AiFailure(StrEnum):
    """Por que a IA não traduziu. O app decide o aviso por estes códigos, e por isso não mudam."""

    KEY_REFUSED = "ai_key_refused"
    NO_CREDIT = "ai_no_credit"
    MODEL_NOT_FOUND = "ai_model_not_found"
    RATE_LIMITED = "ai_rate_limited"
    UNAVAILABLE = "ai_unavailable"
    LIMIT_REACHED = "ai_limit_reached"
    # Sem saber quanto já foi gasto, não dá para garantir o limite.
    USAGE_UNAVAILABLE = "ai_usage_unavailable"


@dataclass(frozen=True, slots=True)
class Translation:
    """Um texto já traduzido."""

    text: str
    source: Language
    target: Language
    engine: Engine = Engine.LOCAL
    # Preenchido quando a pessoa pediu IA, ela falhou e o modelo local traduziu no lugar.
    warning: AiFailure | None = None
