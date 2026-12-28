import uuid
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from pydantic import BaseModel
from structlog.testing import capture_logs

from domain.exceptions import ChicoError
from main import create_app
from settings import Settings

SECRET = "texto da pessoa"  # noqa: S105


class Body(BaseModel):
    number: int


@pytest.fixture
def client() -> Iterator[TestClient]:
    app = create_app(Settings(_env_file=None, environment="development"))

    @app.get("/test/chico-error")
    async def chico_error() -> None:
        raise ChicoError

    @app.get("/test/unexpected")
    async def unexpected() -> None:
        raise RuntimeError(SECRET)

    @app.post("/test/body")
    async def body(body: Body) -> None: ...

    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client


def test_live(client: TestClient) -> None:
    response = client.get("/health/live")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_each_request_has_its_own_id(client: TestClient) -> None:
    ids = {client.get("/health/live").headers["X-Request-ID"] for _ in range(2)}

    assert len(ids) == 2
    assert all(uuid.UUID(value) for value in ids)


@pytest.mark.parametrize(
    ("method", "path", "status", "code"),
    [
        ("GET", "/nao-existe", 404, "not_found"),
        ("POST", "/health/live", 405, "method_not_allowed"),
        ("GET", "/test/chico-error", 400, "chico_error"),
        ("GET", "/test/unexpected", 500, "internal_error"),
        ("POST", "/test/body", 422, "invalid_request"),
    ],
)
def test_errors_follow_the_contract(
    client: TestClient, method: str, path: str, status: int, code: str
) -> None:
    response = client.request(method, path, json={"number": SECRET} if method == "POST" else None)

    assert response.status_code == status
    assert response.headers["content-type"] == "application/problem+json"
    problem = response.json()
    assert problem["code"] == code
    assert problem["status"] == status
    assert problem["request_id"] == response.headers["X-Request-ID"]
    assert SECRET not in response.text


@pytest.mark.parametrize(("method", "path"), [("GET", "/test/unexpected"), ("POST", "/test/body")])
def test_logs_never_have_what_the_person_wrote(client: TestClient, method: str, path: str) -> None:
    with capture_logs() as logs:
        client.request(method, path, json={"number": SECRET} if method == "POST" else None)

    assert logs
    assert SECRET not in str(logs)


def test_docs_only_exist_in_development(client: TestClient) -> None:
    production = TestClient(create_app(Settings(_env_file=None, environment="production")))

    assert client.get("/docs").status_code == 200
    assert production.get("/docs").status_code == 404
    assert production.get("/openapi.json").status_code == 404
