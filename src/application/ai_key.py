"""A chave de IA de quem faz o pedido."""

from typing import Annotated

from fastapi import Header

# No cabeçalho, e não no corpo: o corpo é o que mais acaba copiado em testes e exemplos.
AiKeyHeader = Header(
    alias="X-AI-Key",
    pattern=r"^[\x21-\x7e]{1,300}$",
    description="Sua chave da OpenAI. A API não a guarda.",
)

AiKey = Annotated[str, AiKeyHeader]
OptionalAiKey = Annotated[str | None, AiKeyHeader]
