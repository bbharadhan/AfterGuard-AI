from functools import lru_cache
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from pydantic import SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

REPOSITORY_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    """Runtime settings loaded from environment variables or local .env."""

    model_config = SettingsConfigDict(
        env_file=REPOSITORY_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_env: Literal["development", "test", "production"] = "development"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    database_url: str | None = None
    frontend_origin: str | None = None
    evidence_storage_path: Path | None = None
    evidence_max_bytes: int = 10 * 1024 * 1024
    ai_provider: Literal["openai_compatible"] | None = None
    ai_api_base_url: str | None = None
    ai_api_key: SecretStr | None = None
    ai_model: str | None = None
    ai_request_timeout_seconds: int = 20
    allow_self_registration: bool = False
    session_ttl_hours: int = 12

    @model_validator(mode="after")
    def validate_runtime_security(self) -> "Settings":
        if self.allow_self_registration and self.app_env != "development":
            raise ValueError("Self-registration is only allowed in development.")
        if self.session_ttl_hours < 1 or self.session_ttl_hours > 168:
            raise ValueError("SESSION_TTL_HOURS must be between 1 and 168.")
        if self.evidence_max_bytes < 1 or self.evidence_max_bytes > 50 * 1024 * 1024:
            raise ValueError("EVIDENCE_MAX_BYTES must be between 1 byte and 50 MiB.")
        if self.ai_request_timeout_seconds < 1 or self.ai_request_timeout_seconds > 60:
            raise ValueError("AI_REQUEST_TIMEOUT_SECONDS must be between 1 and 60.")
        if self.app_env == "production" and self.frontend_origin:
            if not self.frontend_origin.startswith("https://"):
                raise ValueError("Production FRONTEND_ORIGIN must use HTTPS.")
        if self.ai_api_base_url:
            parsed = urlsplit(self.ai_api_base_url)
            loopback_http = (
                self.app_env == "development"
                and parsed.scheme == "http"
                and parsed.hostname in {"localhost", "127.0.0.1", "::1"}
            )
            if (
                (parsed.scheme != "https" and not loopback_http)
                or not parsed.hostname
                or parsed.query
                or parsed.fragment
                or parsed.username
                or parsed.password
            ):
                raise ValueError("AI_API_BASE_URL must use HTTPS, except for a loopback development endpoint.")
        return self

    @field_validator("database_url", mode="before")
    @classmethod
    def normalize_database_url(cls, value: object) -> object:
        if value is None or (isinstance(value, str) and not value.strip()):
            return None
        if not isinstance(value, str):
            return value
        parsed = urlsplit(value)
        if parsed.scheme != "postgresql+psycopg":
            raise ValueError("DATABASE_URL must use PostgreSQL with the psycopg driver")
        if not parsed.hostname or not parsed.path.strip("/"):
            raise ValueError("DATABASE_URL must include a database host and name")
        return value

    @field_validator("ai_provider", "ai_api_base_url", "ai_model", mode="before")
    @classmethod
    def normalize_optional_ai_values(cls, value: object) -> object:
        if value is None or (isinstance(value, str) and not value.strip()):
            return None
        if isinstance(value, str):
            return value.strip()
        return value

    @field_validator("frontend_origin")
    @classmethod
    def validate_frontend_origin(cls, value: str | None) -> str | None:
        if value is None or not value.strip():
            return None
        parsed = urlsplit(value.strip())
        if (
            parsed.scheme not in {"http", "https"}
            or not parsed.hostname
            or parsed.path not in {"", "/"}
            or parsed.query
            or parsed.fragment
            or parsed.username
            or parsed.password
        ):
            raise ValueError("FRONTEND_ORIGIN must be a valid HTTP or HTTPS origin")
        return f"{parsed.scheme}://{parsed.netloc}"

    @field_validator("ai_model")
    @classmethod
    def validate_ai_model(cls, value: str | None) -> str | None:
        if value is not None:
            value = value.strip()
            if not value or len(value) > 200:
                raise ValueError("AI_MODEL must contain 1 to 200 characters.")
        return value

    @property
    def ai_is_configured(self) -> bool:
        return bool(
            self.ai_provider
            and self.ai_api_base_url
            and self.ai_api_key
            and self.ai_api_key.get_secret_value().strip()
            and self.ai_model
        )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
