"""Configurações da API, lidas do ambiente ou do arquivo .env."""

from decimal import Decimal
from pathlib import Path
from typing import Literal
from zoneinfo import ZoneInfo

from pydantic import Field, SecretStr, ValidationError, ValidationInfo, field_validator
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
    # Passou disso, o modelo local traduz no lugar da IA.
    ai_timeout_seconds: float = Field(default=10, gt=0, le=60)

    # Onde fica o consumo de IA. Sem ele, a API traduz igual, mas não guarda o consumo.
    database_url: SecretStr | None = None
    # O limite por mês de quem ainda não escolheu o seu, em dólar.
    default_monthly_limit_usd: Decimal = Field(default=Decimal(1), ge=0, le=1000)
    # Onde o mês começa e termina à meia-noite.
    time_zone: ZoneInfo = ZoneInfo("America/Fortaleza")

    # O token vem antes: a conferência do endereço público depende dele.
    access_token: SecretStr | None = Field(default=None, min_length=32)
    public_host: str | None = Field(default=None, pattern=r"^[a-z0-9.-]+$")

    @field_validator("database_url")
    @classmethod
    def _use_async_driver(cls, value: SecretStr | None) -> SecretStr | None:
        """Aceita o endereço comum do PostgreSQL e escolhe o driver que a API usa."""
        if value is None:
            return None
        scheme, separator, rest = value.get_secret_value().partition("://")
        if not separator or scheme not in ("postgres", "postgresql", "postgresql+asyncpg"):
            raise ValueError("precisa começar com postgresql://")
        return SecretStr(f"postgresql+asyncpg://{rest}")

    @field_validator("public_host")
    @classmethod
    def _public_needs_token(cls, value: str | None, info: ValidationInfo) -> str | None:
        """Nunca abre a API para fora sem token."""
        if value is not None and info.data.get("access_token") is None:
            raise ValueError(f"exige também um {ENV_PREFIX}ACCESS_TOKEN válido")
        return value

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
