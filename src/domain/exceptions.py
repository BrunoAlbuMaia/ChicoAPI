"""Erros das regras de negócio. Nenhum sabe que existe HTTP."""


class ChicoError(Exception):
    """Base dos nossos erros.

    O `code` é o que o app usa para decidir o que fazer, e por isso não muda.
    O `title` é o texto para a pessoa.
    """

    code = "chico_error"
    title = "Não foi possível concluir o pedido"
