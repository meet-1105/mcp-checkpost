"""Process settings, loaded from the environment.

Only ``interfaces`` and ``infrastructure`` may import this module. ``domain`` and
``application`` receive the values they need through constructors.
"""

from typing import Literal

from pydantic import HttpUrl, PostgresDsn, RedisDsn
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Settings read from ``BASTION_*`` environment variables or a ``.env`` file."""

    model_config = SettingsConfigDict(env_prefix="BASTION_", env_file=".env", extra="ignore")

    database_url: PostgresDsn
    redis_url: RedisDsn
    otlp_endpoint: HttpUrl | None = None
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
