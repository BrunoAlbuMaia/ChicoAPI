from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from application.controllers.translation_controller import TranslationController
from fakes import FakeDetector, FakeTranslator
from main import create_app
from service.translate_text import TranslateText
from settings import Settings

BASE_URL = "http://127.0.0.1:8000"


@pytest.fixture
def client() -> Iterator[TestClient]:
    controller = TranslationController(TranslateText(FakeTranslator(), FakeDetector(), 20))
    app = create_app(Settings(_env_file=None), controller)
    with TestClient(app, base_url=BASE_URL) as test_client:
        yield test_client


def test_translates(client: TestClient) -> None:
    response = client.post("/v1/translations", json={"text": "refrão"})

    assert response.status_code == 200
    assert response.json() == {"translation": "en(refrão)", "source": "pt", "target": "en"}


@pytest.mark.parametrize(
    ("body", "status", "code"),
    [
        ({"text": "a" * 21}, 413, "text_too_long"),
        ({"text": " \n "}, 422, "invalid_request"),
        ({"text": "hola", "source": "es"}, 422, "invalid_request"),
        ({}, 422, "invalid_request"),
    ],
)
def test_refuses_what_it_cannot_translate(
    client: TestClient, body: dict[str, str], status: int, code: str
) -> None:
    response = client.post("/v1/translations", json=body)

    assert response.status_code == status
    assert response.json()["code"] == code


@pytest.mark.parametrize(
    "headers",
    [
        {"Origin": "https://site-qualquer.com"},
        {"Origin": "null"},
        {"Origin": "http://127.0.0.1:3000"},
        {"Host": "site-qualquer.com"},
    ],
)
def test_refuses_pages_open_in_the_browser(client: TestClient, headers: dict[str, str]) -> None:
    response = client.post("/v1/translations", json={"text": "oi"}, headers=headers)

    assert response.status_code == 403
    assert response.json()["code"] == "forbidden_origin"
    assert response.json()["request_id"] == response.headers["X-Request-ID"]


def test_accepts_its_own_docs_page(client: TestClient) -> None:
    response = client.post("/v1/translations", json={"text": "oi"}, headers={"Origin": BASE_URL})

    assert response.status_code == 200
