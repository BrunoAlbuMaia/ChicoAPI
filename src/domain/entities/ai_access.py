import hashlib
from dataclasses import dataclass, field


def hash_of(key: str) -> str:
    """Identifica a chave sem guardá-la: dela sai sempre o mesmo código, e não há volta."""
    return hashlib.sha256(f"chico-ai-key:{key}".encode()).hexdigest()


@dataclass(frozen=True, slots=True)
class AiAccess:
    """A chave e o modelo de IA de quem fez o pedido. Vale só durante ele, e nunca é guardada."""

    # Fora do repr, para não aparecer em um log por descuido.
    key: str = field(repr=False)
    model: str

    @property
    def key_hash(self) -> str:
        return hash_of(self.key)
