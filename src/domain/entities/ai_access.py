from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class AiAccess:
    """A chave e o modelo de IA de quem fez o pedido. Vale só durante ele, e nunca é guardada."""

    # Fora do repr, para não aparecer em um log por descuido.
    key: str = field(repr=False)
    model: str
