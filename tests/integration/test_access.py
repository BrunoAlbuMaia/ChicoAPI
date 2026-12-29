import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from application.controllers.translation_controller import TranslationController
from fakes import FakeAiTranslator, FakeDetector, FakeTranslator
from main import create_app
from service.translate_text import TranslateText
from settings import Settings

PUBLIC_HOST = "chico.exemplo.com"
TOKEN = "t" * 32


@pytest.fixture
def client() -> TestClient:
    controller = TranslationController(
        TranslateText(FakeTranslator(), FakeAiTranslator(), FakeDetector(), 20)
    )
    settings = Settings(_env_file=None, access_token=SecretStr(TOKEN), public_host=PUBLIC_HOST)
    return TestClient(create_app(settings, controller), base_url=f"http://{PUBLIC_HOST}")


def test_translates_with_the_token(client: TestClient) -> None:
    response = client.post(
        "/v1/translations", json={"text": "oi"}, headers={"Authorization": f"Bearer {TOKEN}"}
    )

    assert response.status_code == 200


@pytest.mark.parametrize(
    "headers",
    [
        {},
        {"Authorization": "Bearer "},
        {"Authorization": f"Bearer {TOKEN}x"},
        {"Authorization": f"Basic {TOKEN}"},
        {"Authorization": TOKEN},
    ],
)
@pytest.mark.parametrize("path", ["/v1/translations", "/docs", "/nao-existe"])
def test_refuses_without_the_right_token(
    client: TestClient, path: str, headers: dict[str, str]
) -> None:
    response = client.post(path, json={"text": "oi"}, headers=headers)

    assert response.status_code == 401
    assert response.json()["code"] == "invalid_token"
    assert response.json()["request_id"] == response.headers["X-Request-ID"]
    assert response.headers["WWW-Authenticate"] == "Bearer"


@pytest.mark.parametrize(
    "headers", [{"Host": "10.0.0.7:8000"}, {"Origin": "https://site-qualquer.com"}]
)
def test_the_token_does_not_replace_the_host_check(
    client: TestClient, headers: dict[str, str]
) -> None:
    response = client.post(
        "/v1/translations",
        json={"text": "oi"},
        headers={"Authorization": f"Bearer {TOKEN}", **headers},
    )

    assert response.status_code == 403


def test_kubernetes_checks_health_without_the_token(client: TestClient) -> None:
    assert client.get("/health/live", headers={"Host": "localhost"}).status_code == 200
