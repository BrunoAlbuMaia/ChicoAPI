"""Erros das regras de negócio. Nenhum sabe que existe HTTP."""

from domain.entities.translation import AiFailure


class ChicoError(Exception):
    """Base dos nossos erros.

    O `code` é o que o app usa para decidir o que fazer, e por isso não muda.
    O `title` é o texto para a pessoa.
    """

    code = "chico_error"
    title = "Não foi possível concluir o pedido"


class TextTooLongError(ChicoError):
    """O texto passou do tamanho que traduzimos de uma vez."""

    code = "text_too_long"
    title = "O texto é grande demais para traduzir de uma vez"


class UsageUnavailableError(ChicoError):
    """O consumo não pode ser consultado: não há banco, ou ele não respondeu."""

    code = "usage_unavailable"
    title = "Não foi possível consultar o consumo agora"


class AiFailedError(Exception):
    """A IA não traduziu. Não chega à pessoa como erro: o modelo local assume."""

    def __init__(self, reason: AiFailure) -> None:
        super().__init__(reason)
        self.reason = reason
