from pathlib import Path

import pytest

from settings import load_settings


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in (
        "CHICO_ENVIRONMENT",
        "CHICO_PORT",
        "CHICO_LOG_LEVEL",
        "CHICO_ACCESS_TOKEN",
        "CHICO_PUBLIC_HOST",
    ):
        monkeypatch.delenv(name, raising=False)


def test_works_without_any_configuration() -> None:
    settings = load_settings(env_file=None)

    assert settings.port == 8000
    assert not settings.is_production


def test_reads_the_env_file(tmp_path: Path) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text("CHICO_PORT=9000\nCHICO_ENVIRONMENT=production\n", encoding="utf-8")

    settings = load_settings(env_file)

    assert settings.port == 9000
    assert settings.is_production


def test_the_example_file_is_valid() -> None:
    assert load_settings(Path(__file__).parents[2] / ".env.example").port == 8000


def test_invalid_value_stops_with_a_clear_message(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CHICO_PORT", "valor-errado")

    with pytest.raises(SystemExit) as stopped:
        load_settings(env_file=None)

    message = str(stopped.value)
    assert "CHICO_PORT" in message
    assert "valor-errado" not in message


@pytest.mark.parametrize("token", [None, "", "curto"])
def test_never_goes_public_without_a_good_token(
    monkeypatch: pytest.MonkeyPatch, token: str | None
) -> None:
    monkeypatch.setenv("CHICO_PUBLIC_HOST", "chico.exemplo.com")
    if token is not None:
        monkeypatch.setenv("CHICO_ACCESS_TOKEN", token)

    with pytest.raises(SystemExit) as stopped:
        load_settings(env_file=None)

    assert "CHICO_PUBLIC_HOST" in str(stopped.value)
    assert "curto" not in str(stopped.value)
