"""Configuração da API validada a partir de variáveis de ambiente."""

from pathlib import Path
from typing import Literal

from pydantic import Field, PostgresDsn, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_CONFIG_PATH = Path(__file__).resolve()
# The source tree runs from <repo>/services/api/app/config.py locally and
# /app/app/config.py in the container image.
if len(_CONFIG_PATH.parents) > 3:
    REPO_ROOT = _CONFIG_PATH.parents[3]
else:
    REPO_ROOT = _CONFIG_PATH.parents[1]
DEFAULT_ENV_FILE = REPO_ROOT / ".env"
DEV_JWT_SECRET = "dev_only_fictitious_secret_change_me"
DEV_INTERNAL_SERVICE_TOKEN = "dev_only_internal_service_token_change_me"


class Settings(BaseSettings):
    """Parâmetros de execução da API.

    Variáveis de ambiente têm precedência sobre o arquivo .env.
    O arquivo .env na raiz do repositório é opcional e não deve conter segredos reais.
    """

    model_config = SettingsConfigDict(
        env_file=str(DEFAULT_ENV_FILE) if DEFAULT_ENV_FILE.is_file() else None,
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "FlowLab API"
    environment: str = Field(default="development", pattern="^(development|test|production)$")
    log_level: str = Field(default="INFO", pattern="^(DEBUG|INFO|WARNING|ERROR|CRITICAL)$")
    database_url: PostgresDsn = (
        "postgresql+psycopg://flowlab:flowlab_dev_only@localhost:5432/flowlab"  # type: ignore[assignment]
    )
    db_connect_timeout_seconds: float = Field(default=5.0, gt=0)
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:3000"])

    jwt_secret: SecretStr = Field(default=SecretStr(DEV_JWT_SECRET))
    internal_service_token: SecretStr = Field(default=SecretStr(DEV_INTERNAL_SERVICE_TOKEN))
    queue_service_url: str = "http://queue-service:8010"
    provider_adapter_url: str = "http://provider-adapter:8012"
    provider_timeout_seconds: float = Field(default=8.0, gt=0, le=60)
    guest_mode_enabled: bool = True
    guest_email: str = "guest@flowlab.example.com"
    guest_password: SecretStr = Field(default=SecretStr("dev_only_guest_access_change_me"))
    outbox_poll_interval_seconds: float = Field(default=2.0, gt=0, le=60)
    outbox_batch_size: int = Field(default=50, gt=0, le=500)
    jwt_algorithm: Literal["HS256"] = "HS256"
    access_token_expire_minutes: int = Field(default=30, gt=0)
    login_rate_limit_max_attempts: int = Field(default=10, gt=0)
    login_rate_limit_window_seconds: int = Field(default=60, gt=0)
    max_campaign_recipients: int = Field(default=100, gt=0, le=1000)

    @model_validator(mode="after")
    def validate_production_secrets(self) -> "Settings":
        if (
            self.environment == "production"
            and self.jwt_secret.get_secret_value() == DEV_JWT_SECRET
        ):
            raise ValueError("JWT_SECRET deve ser configurado explicitamente em produção.")
        if (
            self.environment == "production"
            and self.internal_service_token.get_secret_value() == DEV_INTERNAL_SERVICE_TOKEN
        ):
            raise ValueError(
                "INTERNAL_SERVICE_TOKEN deve ser configurado explicitamente em produção."
            )
        if self.environment == "production" and self.guest_mode_enabled:
            raise ValueError("GUEST_MODE_ENABLED deve ser false em produção.")
        return self

    @property
    def sync_database_url(self) -> str:
        """URL no formato exigido pelo SQLAlchemy/Alembic (driver síncrono)."""
        return str(self.database_url)


settings = Settings()
