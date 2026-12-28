"""O único lugar que conhece as classes concretas e as entrega a quem precisa."""

from infrastructure.logs import configure_logs
from settings import Settings


def prepare(settings: Settings) -> None:
    """Prepara o que a API precisa antes de atender. O tradutor entra aqui na Sprint 2."""
    configure_logs(level=settings.log_level, as_json=settings.is_production)
