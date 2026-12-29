"""O único lugar que conhece as classes concretas e as entrega a quem precisa."""

import httpx2

from application.controllers.translation_controller import TranslationController
from infrastructure.ai.openai_translator import OpenAITranslator
from infrastructure.logs import configure_logs
from infrastructure.translation.ctranslate2_translator import (
    CTranslate2Translator,
    MissingModelsError,
)
from infrastructure.translation.py3langid_detector import Py3LangidDetector
from service.translate_text import TranslateText
from settings import Settings


def prepare(settings: Settings) -> None:
    """Prepara o que a API precisa antes de atender."""
    configure_logs(level=settings.log_level, as_json=settings.is_production)


def build_translation_controller(
    settings: Settings, http_client: httpx2.AsyncClient
) -> TranslationController:
    """Monta o tradutor. Sem os modelos, encerra dizendo como baixá-los."""
    try:
        translator = CTranslate2Translator(settings.models_dir, settings.translation_threads)
    except MissingModelsError:
        raise SystemExit(
            "Faltam os modelos de tradução. Baixe com:\n"
            "  uv run python -m infrastructure.translation.download"
        ) from None

    return TranslationController(
        TranslateText(
            translator=translator,
            ai_translator=OpenAITranslator(http_client, settings.ai_timeout_seconds),
            detector=Py3LangidDetector(),
            max_length=settings.max_text_length,
        )
    )
