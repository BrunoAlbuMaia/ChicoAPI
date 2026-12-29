"""Formatos de entrada e saída, como no CONTRATO."""

from typing import Annotated

from pydantic import BaseModel, Field

from domain.entities.language import Language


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

    model_config = {
        "json_schema_extra": {"examples": [{"text": "Essa música não sai da minha cabeça!"}]}
    }


class TranslationResponse(BaseModel):
    translation: str
    source: Language
    target: Language
