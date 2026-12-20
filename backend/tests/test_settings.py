import pytest
from pydantic import ValidationError

from app.core.settings import Settings


def test_blank_database_url_is_treated_as_unconfigured() -> None:
    settings = Settings(_env_file=None, database_url="   ")

    assert settings.database_url is None


def test_database_url_requires_postgresql_psycopg() -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, database_url="sqlite:///local.db")


def test_frontend_origin_is_normalized() -> None:
    settings = Settings(_env_file=None, frontend_origin="https://example.test/")

    assert settings.frontend_origin == "https://example.test"


def test_frontend_origin_rejects_paths() -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, frontend_origin="https://example.test/app")


def test_self_registration_cannot_be_enabled_outside_development() -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, app_env="production", allow_self_registration=True)


def test_production_frontend_origin_must_use_https() -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, app_env="production", frontend_origin="http://example.test")
