from pathlib import Path

import pytest
from pydantic import ValidationError

from mcp_bastion.config import Settings

REPO_ROOT = Path(__file__).resolve().parents[2]
ENV_VARS = (
    "BASTION_DATABASE_URL",
    "BASTION_REDIS_URL",
    "BASTION_OTLP_ENDPOINT",
    "BASTION_LOG_LEVEL",
)


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ENV_VARS:
        monkeypatch.delenv(name, raising=False)


def test_settings_load_from_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BASTION_DATABASE_URL", "postgresql+asyncpg://u:p@db:5432/bastion")
    monkeypatch.setenv("BASTION_REDIS_URL", "redis://cache:6379/0")
    monkeypatch.setenv("BASTION_OTLP_ENDPOINT", "http://jaeger:4317")
    monkeypatch.setenv("BASTION_LOG_LEVEL", "DEBUG")

    settings = Settings(_env_file=None)

    assert str(settings.database_url) == "postgresql+asyncpg://u:p@db:5432/bastion"
    assert str(settings.redis_url) == "redis://cache:6379/0"
    assert str(settings.otlp_endpoint) == "http://jaeger:4317/"
    assert settings.log_level == "DEBUG"


def test_settings_require_connection_urls() -> None:
    with pytest.raises(ValidationError) as excinfo:
        Settings(_env_file=None)

    missing = {error["loc"][0] for error in excinfo.value.errors()}
    assert missing == {"database_url", "redis_url"}


def test_env_example_is_a_complete_valid_config() -> None:
    settings = Settings(_env_file=REPO_ROOT / ".env.example")

    assert settings.database_url.scheme == "postgresql+asyncpg"
    assert settings.otlp_endpoint is not None
