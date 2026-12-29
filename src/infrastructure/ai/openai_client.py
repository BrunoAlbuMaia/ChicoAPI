"""O único caminho até a OpenAI: respeita o limite e anota o gasto de cada chamada."""

import asyncio
import time
import uuid
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

import httpx2
import structlog

from domain.entities.ai_access import AiAccess
from domain.entities.ai_usage import AiCallStatus, AiFeature, AiUsage, UsageItem, UsageUnit
from domain.entities.translation import AiFailure
from domain.exceptions import AiFailedError
from domain.interfaces.spending_guard import SpendingGuard
from domain.interfaces.usage_ledger import UsageLedger
from infrastructure.ai.prices import price_of

URL = "https://api.openai.com/v1/responses"
PROVIDER = "openai"

# O raciocínio custa mais e demora. Nem todo modelo aceita desligá-lo: uns pedem ao menos
# "low", e outros não conhecem a opção.
EFFORTS = ("none", "low", None)

log = structlog.get_logger()


class OpenAIClient:
    def __init__(
        self,
        client: httpx2.AsyncClient,
        ledger: UsageLedger,
        guard: SpendingGuard,
        timeout_seconds: float,
    ) -> None:
        self._client = client
        self._ledger = ledger
        self._guard = guard
        self._timeout_seconds = timeout_seconds
        # O que cada modelo aceita, para não descobrir de novo a cada pedido.
        self._efforts: dict[str, str | None] = {}

    async def respond(
        self, feature: AiFeature, access: AiAccess, body: dict[str, Any]
    ) -> dict[str, Any]:
        """Devolve a resposta da OpenAI. Qualquer falha vira AiFailedError."""
        # Recusado aqui, o pedido nem sai: não custa nada e não é anotado.
        await self._guard.check(access.key_hash)

        started_at = time.perf_counter()
        created_at = datetime.now(UTC)
        status, reason = AiCallStatus.FAILED, AiFailure.UNAVAILABLE
        items: tuple[UsageItem, ...] = ()
        answer: dict[str, Any] | None = None
        try:
            async with asyncio.timeout(self._timeout_seconds):
                answer = await self._post(access, body)
            status, items = AiCallStatus.COMPLETED, _read_items(access.model, answer)
        except AiFailedError as error:
            reason = error.reason
        except (TimeoutError, httpx2.TimeoutException):
            status = AiCallStatus.TIMED_OUT
        except (httpx2.HTTPError, ValueError, TypeError) as error:
            # Só o tipo: a mensagem poderia trazer um pedaço do texto.
            log.warning("ai_error", error_type=type(error).__name__)

        usage = AiUsage(
            key_hash=access.key_hash,
            feature=feature,
            provider=PROVIDER,
            model=access.model,
            status=status,
            created_at=created_at,
            duration_ms=round((time.perf_counter() - started_at) * 1000),
            items=items,
            request_id=_current_request_id(),
            error_code=None if answer else reason.value,
        )
        log.info(
            "ai_usage",
            feature=feature.value,
            model=usage.model,
            status=status.value,
            cost_usd=None if usage.cost_usd is None else str(usage.cost_usd),
            **{item.unit.value: int(item.quantity) for item in items},
        )
        # Uma chave recusada não é de ninguém: anotar só encheria o banco.
        if reason is not AiFailure.KEY_REFUSED:
            await self._ledger.record(usage)
        if answer is None:
            raise AiFailedError(reason)
        return answer

    async def _post(self, access: AiAccess, body: dict[str, Any]) -> dict[str, Any]:
        # A OpenAI não guarda a resposta para consulta depois.
        body = {**body, "model": access.model, "store": False}
        known = access.model in self._efforts
        for effort in (self._efforts[access.model],) if known else EFFORTS:
            reasoning = {"reasoning": {"effort": effort}} if effort else {}
            response = await self._client.post(
                URL, json=body | reasoning, headers={"Authorization": f"Bearer {access.key}"}
            )
            if response.is_success:
                answer = response.json()
                if not isinstance(answer, dict):
                    raise AiFailedError(AiFailure.UNAVAILABLE)
                self._efforts[access.model] = effort
                return answer
            error = _read_error(response)
            if not str(error.get("param")).startswith("reasoning"):
                raise AiFailedError(_reason(response.status_code, error.get("code")))
        raise AiFailedError(AiFailure.UNAVAILABLE)


def _read_items(model: str, answer: dict[str, Any]) -> tuple[UsageItem, ...]:
    """A OpenAI inclui no total de entrada o que veio do cache, que é mais barato."""
    usage = answer.get("usage") or {}
    total_input = int(usage.get("input_tokens") or 0)
    cached = int((usage.get("input_tokens_details") or {}).get("cached_tokens") or 0)
    quantities = {
        UsageUnit.INPUT_TOKENS: total_input - cached,
        UsageUnit.CACHED_INPUT_TOKENS: cached,
        UsageUnit.OUTPUT_TOKENS: int(usage.get("output_tokens") or 0),
    }
    return tuple(
        UsageItem(unit, Decimal(quantity), price_of(model, unit))
        for unit, quantity in quantities.items()
        if quantity > 0
    )


def _current_request_id() -> uuid.UUID | None:
    value = structlog.contextvars.get_contextvars().get("request_id")
    return uuid.UUID(value) if value else None


def _read_error(response: httpx2.Response) -> dict[str, Any]:
    try:
        error = response.json()["error"]
    except (ValueError, KeyError, TypeError):
        return {}
    return error if isinstance(error, dict) else {}


def _reason(status: int, code: object) -> AiFailure:
    if code == "insufficient_quota":
        return AiFailure.NO_CREDIT
    if code == "model_not_found" or status == 404:
        return AiFailure.MODEL_NOT_FOUND
    if status in (401, 403):
        return AiFailure.KEY_REFUSED
    if status == 429:
        return AiFailure.RATE_LIMITED
    return AiFailure.UNAVAILABLE
