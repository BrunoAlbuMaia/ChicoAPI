"""Configurações da API, lidas do ambiente ou do arquivo .env."""

from pathlib import Path
from typing import Literal

from pydantic import Field, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_PREFIX = "CHICO_"
PROJECT_DIR = Path(__file__).parent.parent
ENV_FILE = PROJECT_DIR / ".env"


class Settings(BaseSettings):
    """As escolhas de cada ambiente. Os valores iniciais servem para o próprio computador."""

    model_config = SettingsConfigDict(env_prefix=ENV_PREFIX, extra="ignore", frozen=True)

    environment: Literal["development", "production"] = "development"
    port: int = Field(default=8000, ge=1, le=65535)
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"

    models_dir: Path = PROJECT_DIR / "models"
    translation_threads: int = Field(default=4, ge=1, le=64)
    max_text_length: int = Field(default=5000, ge=1, le=50_000)

    @property
    def is_production(self) -> bool:
        return self.environment == "production"


def load_settings(env_file: Path | None = ENV_FILE) -> Settings:
    """Lê as configurações. Se algo estiver errado, encerra dizendo o quê."""
    try:
        return Settings(_env_file=env_file)
    except ValidationError as error:
        # O valor recebido não aparece, porque um dia pode ser um segredo.
        problems = [
            f"  {ENV_PREFIX}{str(item['loc'][0]).upper()}: {item['msg']}" for item in error.errors()
        ]
        raise SystemExit("\n".join(["Configuração inválida:", *problems])) from None
