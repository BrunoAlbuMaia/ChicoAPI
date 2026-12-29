"""Formatos de entrada e saída, como no CONTRATO."""

from typing import Annotated

from pydantic import BaseModel, Field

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
