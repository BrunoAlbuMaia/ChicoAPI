"""A OpenAI aqui é simulada: os testes não gastam nem dependem da internet."""

import asyncio
import json
from collections.abc import Callable
from typing import Any

import httpx2
import pytest
from structlog.testing import capture_logs

from domain.entities.ai_access import AiAccess
from domain.entities.language import Language
from domain.entities.translation import AiFailure
from domain.exceptions import AiFailedError
from infrastructure.ai.openai_translator import OpenAITranslator

ACCESS = AiAccess("sk-chave-de-teste", "gpt-6-luna")
SECRET = "texto da pessoa"  # noqa: S105

Handler = Callable[[httpx2.Request], httpx2.Response]


def answer(*lines: str, status: str = "completed") -> httpx2.Response:
    content = [{"type": "output_text", "text": json.dumps({"lines": lines})}]
    output = [{"type": "reasoning"}, {"type": "message", "content": content}]
    return httpx2.Response(200, json={"status": status, "output": output})


def refusal(status: int, **error: Any) -> httpx2.Response:
    return httpx2.Response(status, json={"error": error})


def translate(handler: Handler, *texts: list[str]) -> list[list[str]]:
    async def run() -> list[list[str]]:
        async with httpx2.AsyncClient(transport=httpx2.MockTransport(handler)) as client:
            translator = OpenAITranslator(client, timeout_seconds=5)
            return [
                await translator.translate(lines, Language.PORTUGUESE, Language.ENGLISH, ACCESS)
                for lines in texts
            ]

    return asyncio.run(run())


def test_sends_the_key_the_model_and_the_text() -> None:
    requests: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        requests.append(request)
        return answer("Hi!", "Bye\n now")

    assert translate(handler, ["Oi!", "Tchau"]) == [["Hi!", "Bye now"]]

    body = json.loads(requests[0].content)
    assert requests[0].url == "https://api.openai.com/v1/responses"
    assert requests[0].headers["Authorization"] == f"Bearer {ACCESS.key}"
    assert body["model"] == ACCESS.model
    assert body["reasoning"] == {"effort": "none"}
    assert body["store"] is False
    assert json.loads(body["input"]) == {"lines": ["Oi!", "Tchau"]}
    assert ACCESS.key not in requests[0].content.decode()


@pytest.mark.parametrize(("accepted", "first_try"), [("low", 2), (None, 3)])
def test_finds_the_reasoning_each_model_accepts_only_once(
    accepted: str | None, first_try: int
) -> None:
    efforts: list[str | None] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        effort = json.loads(request.content).get("reasoning", {}).get("effort")
        efforts.append(effort)
        return answer("Hi") if effort == accepted else refusal(400, param="reasoning.effort")

    translate(handler, ["Oi"], ["Oi"])

    assert len(efforts) == first_try + 1
    assert efforts[-1] == accepted


@pytest.mark.parametrize(
    ("response", "reason"),
    [
        (refusal(401, code="invalid_api_key"), AiFailure.KEY_REFUSED),
        (refusal(403), AiFailure.KEY_REFUSED),
        (refusal(429, code="insufficient_quota"), AiFailure.NO_CREDIT),
        (refusal(429, code="rate_limit_exceeded"), AiFailure.RATE_LIMITED),
        (refusal(404, code="model_not_found"), AiFailure.MODEL_NOT_FOUND),
        (refusal(400, param="text.format"), AiFailure.UNAVAILABLE),
        (httpx2.Response(502, text="<html>"), AiFailure.UNAVAILABLE),
        (httpx2.Response(200, text="<html>"), AiFailure.UNAVAILABLE),
        (httpx2.Response(200, json={"status": "completed", "output": []}), AiFailure.UNAVAILABLE),
        (answer("Uma", "Duas"), AiFailure.UNAVAILABLE),
        (answer("Cortada", status="incomplete"), AiFailure.UNAVAILABLE),
    ],
)
def test_every_failure_has_a_reason_and_leaks_nothing(
    response: httpx2.Response, reason: AiFailure
) -> None:
    with capture_logs() as logs, pytest.raises(AiFailedError) as failed:
        translate(lambda _: response, [SECRET])

    assert failed.value.reason is reason
    assert logs[-1]["event"] == "ai_failed"
    assert SECRET not in str(logs)
    assert ACCESS.key not in str(logs)


@pytest.mark.parametrize("error", [httpx2.ConnectError("caiu"), TimeoutError()])
def test_a_network_problem_is_not_an_unexpected_error(error: Exception) -> None:
    def handler(_: httpx2.Request) -> httpx2.Response:
        raise error

    with pytest.raises(AiFailedError) as failed:
        translate(handler, ["Oi"])

    assert failed.value.reason is AiFailure.UNAVAILABLE
