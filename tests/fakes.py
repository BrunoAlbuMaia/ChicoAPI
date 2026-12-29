from collections.abc import Sequence
from datetime import UTC, datetime
from decimal import Decimal

from application.controllers.translation_controller import TranslationController
from application.controllers.usage_controller import UsageController
from bootstrap import Services
from domain.entities.ai_access import AiAccess
from domain.entities.ai_usage import AiUsage, UsageSummary
from domain.entities.language import Language
from domain.entities.translation import AiFailure
from domain.exceptions import AiFailedError
from domain.interfaces.ai_translator import AiTranslator
from domain.interfaces.language_detector import LanguageDetector
from domain.interfaces.limit_repository import LimitRepository
from domain.interfaces.translator import Translator
from domain.interfaces.usage_ledger import UsageLedger
from service.monthly_budget import MonthlyBudget
from service.translate_text import TranslateText


class FakeTranslator(Translator):
    """Marca a frase em vez de traduzir e guarda o que recebeu."""

    def __init__(self) -> None:
        self.received: list[str] = []

    async def translate(
        self, sentences: Sequence[str], source: Language, target: Language
    ) -> list[str]:
        self.received.extend(sentences)
        return [f"{target}({sentence})" for sentence in sentences]


class FakeAiTranslator(AiTranslator):
    """Marca a linha como traduzida pela IA, ou falha pelo motivo pedido."""

    def __init__(self, failure: AiFailure | None = None) -> None:
        self.failure = failure
        self.received: list[str] = []
        self.access: AiAccess | None = None

    async def translate(
        self, lines: Sequence[str], source: Language, target: Language, access: AiAccess
    ) -> list[str]:
        self.received.extend(lines)
        self.access = access
        if self.failure:
            raise AiFailedError(self.failure)
        return [f"ia-{target}({line})" for line in lines]


class FakeDetector(LanguageDetector):
    def __init__(self, language: Language = Language.PORTUGUESE) -> None:
        self.language = language

    def detect(self, text: str) -> Language:
        return self.language


class FakeUsageLedger(UsageLedger):
    """Guarda na memória e devolve o resumo combinado."""

    def __init__(self, summary: UsageSummary | None = None) -> None:
        self.recorded: list[AiUsage] = []
        self.asked: list[tuple[str, datetime, datetime]] = []
        self._summary = summary

    async def record(self, usage: AiUsage) -> None:
        self.recorded.append(usage)

    async def summarize(self, key_hash: str, since: datetime, until: datetime) -> UsageSummary:
        self.asked.append((key_hash, since, until))
        return self._summary or UsageSummary(since, until, ())


class FakeLimitRepository(LimitRepository):
    def __init__(self) -> None:
        self.saved: dict[str, Decimal] = {}

    async def get(self, key_hash: str) -> Decimal | None:
        return self.saved.get(key_hash)

    async def save(self, key_hash: str, limit_usd: Decimal) -> None:
        self.saved[key_hash] = limit_usd


def fake_services(max_length: int, ledger: UsageLedger | None = None) -> Services:
    translate_text = TranslateText(FakeTranslator(), FakeAiTranslator(), FakeDetector(), max_length)
    return Services(
        translation=TranslationController(translate_text),
        usage=UsageController(
            MonthlyBudget(ledger or FakeUsageLedger(), FakeLimitRepository(), Decimal(1), UTC)
        ),
    )
