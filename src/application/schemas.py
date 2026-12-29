"""Formatos de entrada e saída, como no CONTRATO."""

from datetime import datetime
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, Field, PlainSerializer

from domain.entities.language import Language
from domain.entities.translation import AiFailure, Engine

# O mais barato da OpenAI, usado quando a chave vem sem o modelo.
DEFAULT_AI_MODEL = "gpt-6-luna"


class TranslationRequest(BaseModel):
    text: Annotated[
        str, Field(pattern=r"\S", description="O texto. As quebras de linha são mantidas.")
    ]
    source: Annotated[
        Language | None, Field(description="O idioma do texto. Vazio, a API descobre.")
    ] = None
    target: Annotated[
        Language | None, Field(description="Para qual idioma. Vazio, traduz para o outro.")
    ] = None
    model: Annotated[
        str,
        Field(
            pattern=r"^[A-Za-z0-9._:-]{1,100}$",
            description="O modelo da OpenAI. Só vale junto com o cabeçalho X-AI-Key.",
        ),
    ] = DEFAULT_AI_MODEL

    model_config = {
        "json_schema_extra": {"examples": [{"text": "Essa música não sai da minha cabeça!"}]}
    }


class TranslationResponse(BaseModel):
    translation: str
    source: Language
    target: Language
    engine: Annotated[Engine, Field(description="Quem traduziu: a IA ou o modelo local.")]
    warning: Annotated[
        AiFailure | None,
        Field(description="Por que a IA não traduziu, quando ela foi pedida e falhou."),
    ]


# Em número comum: o Decimal viraria texto, e valores pequenos sairiam como "1E-5".
JsonNumber = Annotated[Decimal, PlainSerializer(float, return_type=float)]


class FeatureUsageResponse(BaseModel):
    feature: str
    calls: int
    cost_usd: JsonNumber
    calls_without_cost: int
    quantities: Annotated[
        dict[str, JsonNumber], Field(description="Quanto foi usado de cada unidade cobrada.")
    ]


class MonthlyLimitRequest(BaseModel):
    limit_usd: Annotated[
        Decimal,
        Field(ge=Decimal("0.01"), le=1000, decimal_places=2, description="Em dólar, por mês."),
    ]


class UsageResponse(BaseModel):
    since: datetime
    until: datetime
    calls: int
    cost_usd: Annotated[JsonNumber, Field(description="Estimado pelos preços de tabela.")]
    calls_without_cost: Annotated[
        int, Field(description="Chamadas que podem ter custado algo que a API não sabe calcular.")
    ]
    limit_usd: Annotated[JsonNumber, Field(description="O limite do mês.")]
    remaining_usd: Annotated[JsonNumber, Field(description="Quanto falta para o limite.")]
    limit_reached: Annotated[
        bool, Field(description="Se verdadeiro, a IA para até o mês virar ou o limite aumentar.")
    ]
    features: list[FeatureUsageResponse]
