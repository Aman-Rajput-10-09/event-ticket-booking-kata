from app.core.config import Settings, normalize_asyncpg_url


def test_normalize_asyncpg_url_preserves_local_url() -> None:
    local = "postgresql+asyncpg://postgres:postgres@localhost:5432/event_booking"
    assert normalize_asyncpg_url(local) == local


def test_normalize_asyncpg_url_converts_neon_scheme_and_tls_params() -> None:
    neon_url = (
        "postgresql://user:pass@ep-cool-leaf-1234-pooler.us-east-2.aws.neon.tech/"
        "neondb?sslmode=require&channel_binding=require"
    )
    assert normalize_asyncpg_url(neon_url) == (
        "postgresql+asyncpg://user:pass@ep-cool-leaf-1234-pooler.us-east-2.aws.neon.tech/"
        "neondb?ssl=require"
    )


def test_settings_alembic_database_url_prefers_unpooled() -> None:
    s = Settings(
        DATABASE_URL="postgresql://u:p@ep-x-pooler.aws.neon.tech/neondb?sslmode=require",
        DATABASE_URL_UNPOOLED="postgresql://u:p@ep-x.aws.neon.tech/neondb?sslmode=require",
    )
    assert s.DATABASE_URL == "postgresql+asyncpg://u:p@ep-x-pooler.aws.neon.tech/neondb?ssl=require"
    assert s.alembic_database_url == (
        "postgresql+asyncpg://u:p@ep-x.aws.neon.tech/neondb?ssl=require"
    )


def test_settings_alembic_database_url_falls_back_to_pooled() -> None:
    s = Settings(
        DATABASE_URL="postgresql+asyncpg://postgres:postgres@localhost:5432/event_booking",
        DATABASE_URL_UNPOOLED="",
    )
    assert s.DATABASE_URL_UNPOOLED is None
    assert s.alembic_database_url == s.DATABASE_URL
