"""O único lugar que conhece as classes concretas e as entrega a quem precisa."""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass

import httpx2
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from application.controllers.translation_controller import TranslationController
from application.controllers.usage_controller import UsageController
from infrastructure.ai.openai_client import OpenAIClient
from infrastructure.ai.openai_translator import OpenAITranslator
from infrastructure.database.limit_repository import NoLimitRepository, PostgresLimitRepository
from infrastructure.database.usage_ledger import NoUsageLedger, PostgresUsageLedger
from infrastructure.logs import configure_logs
from infrastructure.translation.ctranslate2_translator import (
    CTranslate2Translator,
    MissingModelsError,
)
from infrastructure.translation.py3langid_detector import Py3LangidDetector
from service.monthly_budget import MonthlyBudget, NoBudget
from service.translate_text import TranslateText
from settings import Settings

# Cada conexão também gasta memória no PostgreSQL.
DATABASE_CONNECTIONS = 5


async def _nothing_to_close() -> None: ...


@dataclass(frozen=True, slots=True)
class Services:
    """O que a API usa para atender, e como encerrar tudo."""

    translation: TranslationController
    usage: UsageController
    close: Callable[[], Awaitable[None]] = _nothing_to_close


def prepare(settings: Settings) -> None:
    """Prepara o que a API precisa antes de atender."""
    configure_logs(level=settings.log_level, as_json=settings.is_production)


def build_services(settings: Settings) -> Services:
    """Monta a API. Sem os modelos de tradução, encerra dizendo como baixá-los."""
    try:
        translator = CTranslate2Translator(settings.models_dir, settings.translation_threads)
    except MissingModelsError:
        raise SystemExit(
            "Faltam os modelos de tradução. Baixe com:\n"
            "  uv run python -m infrastructure.translation.download"
        ) from None

    # Um de cada para toda a API: abrir uma conexão a cada pedido atrasaria a resposta.
    http_client = httpx2.AsyncClient(timeout=settings.ai_timeout_seconds)
    engine = _create_engine(settings)
    ledger = PostgresUsageLedger(engine) if engine else NoUsageLedger()
    limits = PostgresLimitRepository(engine) if engine else NoLimitRepository()
    budget = MonthlyBudget(ledger, limits, settings.default_monthly_limit_usd, settings.time_zone)
    openai = OpenAIClient(
        http_client, ledger, budget if engine else NoBudget(), settings.ai_timeout_seconds
    )

    async def close() -> None:
        await http_client.aclose()
        if engine:
            await engine.dispose()

    return Services(
        translation=TranslationController(
            TranslateText(
                translator=translator,
                ai_translator=OpenAITranslator(openai),
                detector=Py3LangidDetector(),
                max_length=settings.max_text_length,
            )
        ),
        usage=UsageController(budget),
        close=close,
    )


def _create_engine(settings: Settings) -> AsyncEngine | None:
    if settings.database_url is None:
        return None
    return create_async_engine(
        settings.database_url.get_secret_value(),
        pool_size=DATABASE_CONNECTIONS,
        max_overflow=0,
        # O banco pode ter reiniciado desde o último uso.
        pool_pre_ping=True,
        # Os valores poderiam aparecer na mensagem de um erro.
        hide_parameters=True,
    )
