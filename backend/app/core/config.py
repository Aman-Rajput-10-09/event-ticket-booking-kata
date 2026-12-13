from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


def normalize_asyncpg_url(url: str) -> str:
    """Normalize Postgres URLs for SQLAlchemy + asyncpg and supported TLS options."""
    if not url:
        return url

    parts = urlsplit(url)
    scheme = parts.scheme
    if scheme in ("postgres", "postgresql"):
        scheme = "postgresql+asyncpg"

    query_params = dict(parse_qsl(parts.query, keep_blank_values=True))
    query_params.pop("channel_binding", None)

    sslmode = query_params.pop("sslmode", None)
    if sslmode and "ssl" not in query_params:
        query_params["ssl"] = sslmode

    new_query = urlencode(query_params)
    return urlunsplit((scheme, parts.netloc, parts.path, new_query, parts.fragment))


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env file."""

    APP_NAME: str = "Event Ticket Booking System"
    DEBUG: bool = False

    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/event_booking"
    DATABASE_URL_UNPOOLED: str | None = None
    TEST_DATABASE_URL: str = (
        "postgresql+asyncpg://postgres:postgres@localhost:5432/event_booking_test"
    )

    JWT_SECRET_KEY: str = "change-me-in-production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    CORS_ORIGINS: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @field_validator("DATABASE_URL", "TEST_DATABASE_URL", mode="before")
    @classmethod
    def _normalize_required_db_url(cls, value: str) -> str:
        return normalize_asyncpg_url(value)

    @field_validator("DATABASE_URL_UNPOOLED", mode="before")
    @classmethod
    def _normalize_optional_db_url(cls, value: str | None) -> str | None:
        if value is None or value == "":
            return None
        return normalize_asyncpg_url(value)

    @property
    def alembic_database_url(self) -> str:
        """Prefer direct/unpooled connection for Alembic migrations when provided."""
        return self.DATABASE_URL_UNPOOLED or self.DATABASE_URL


settings = Settings()
