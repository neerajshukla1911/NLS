from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import os
from pathlib import Path

from dotenv import load_dotenv


BACKEND_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(BACKEND_ROOT / ".env")


def _parse_bool(raw_value: str | None, *, default: bool) -> bool:
    if raw_value is None:
        return default
    return raw_value.strip().lower() in {"1", "true", "yes", "on"}


def _parse_int(raw_value: str | None, *, default: int) -> int:
    if raw_value is None:
        return default
    return int(raw_value)


def _parse_origins(raw_value: str | None) -> tuple[str, ...]:
    if not raw_value:
        return ("http://localhost:3000",)
    return tuple(origin.strip() for origin in raw_value.split(",") if origin.strip())


@dataclass(frozen=True)
class Settings:
    app_name: str
    api_prefix: str
    database_url: str
    cors_origins: tuple[str, ...]
    default_loan_days: int
    auto_create_tables: bool
    database_pool_size: int
    database_max_overflow: int
    database_pool_timeout: int
    default_page_size: int
    max_page_size: int


@lru_cache
def get_settings() -> Settings:
    return Settings(
        app_name=os.getenv("APP_NAME", "Neighborhood Library Service"),
        api_prefix=os.getenv("API_PREFIX", "/api"),
        database_url=os.getenv(
            "DATABASE_URL",
            "postgresql+psycopg://library:library@localhost:5432/neighborhood_library",
        ),
        cors_origins=_parse_origins(os.getenv("BACKEND_CORS_ORIGINS")),
        default_loan_days=_parse_int(os.getenv("DEFAULT_LOAN_DAYS"), default=14),
        auto_create_tables=_parse_bool(os.getenv("AUTO_CREATE_TABLES"), default=False),
        database_pool_size=_parse_int(os.getenv("DB_POOL_SIZE"), default=20),
        database_max_overflow=_parse_int(os.getenv("DB_MAX_OVERFLOW"), default=20),
        database_pool_timeout=_parse_int(os.getenv("DB_POOL_TIMEOUT"), default=10),
        default_page_size=_parse_int(os.getenv("DEFAULT_PAGE_SIZE"), default=50),
        max_page_size=_parse_int(os.getenv("MAX_PAGE_SIZE"), default=200),
    )
