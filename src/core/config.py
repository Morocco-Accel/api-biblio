import os
from functools import lru_cache
from pathlib import Path
from urllib.parse import quote_plus

from pydantic_settings import BaseSettings, SettingsConfigDict

# APP_ENV picks the env file: "dev" (default) reads .env.dev, "production" reads .env.production.
# It is read straight from the process environment, not from a file, so it can select the file.
# Anchored to the project root so the lookup doesn't depend on the working directory.
APP_ENV = os.environ.get("APP_ENV", "dev").strip().lower()
if APP_ENV not in ("dev", "production"):
    raise RuntimeError(f"APP_ENV must be 'dev' or 'production', got {APP_ENV!r}")
ENV_FILE = Path(__file__).resolve().parents[2] / f".env.{APP_ENV}"


class Settings(BaseSettings):
    """Application settings. Real environment variables override the values in ENV_FILE."""

    model_config = SettingsConfigDict(env_file=ENV_FILE, extra="ignore")

    MYSQL_HOST: str
    MYSQL_PORT: int
    MYSQL_USER: str
    MYSQL_DATABASE: str
    SECRET_KEY: str
    MYSQL_PASSWORD: str = ""
    # Set to true for hosted MySQL that requires TLS (e.g. Aiven). Off for the local server.
    MYSQL_SSL: bool = False
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    # On by default: at startup, the app adds fictitious books, authors and publishers for testing.
    # Idempotent, so redeploys don't duplicate them. Set to false to stop seeding.
    SEED_MOCK_CATALOGUE: bool = True
    # Inject the mock dataset (src/seeds/seed_mock_data.sql) once, at startup. Skipped when it is
    # already there. Off by default: enable it per environment on purpose.
    SEED_MOCK_DATA: bool = False
    # Apply Alembic migrations at startup. Set false when migrations are run from another machine.
    MIGRATIONS_AU_DEMARRAGE: bool = True
    # Origins allowed to call the API from a browser, comma-separated, e.g. https://example.com.
    # Empty = no cross-origin browser access.
    CORS_ORIGINS: str = ""

    @property
    def origines_cors(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def DATABASE_URL(self) -> str:
        """SQLAlchemy URL built from the MYSQL_* keys; the password is URL-encoded."""
        user = quote_plus(self.MYSQL_USER)
        password = quote_plus(self.MYSQL_PASSWORD)
        return (
            f"mysql+pymysql://{user}:{password}"
            f"@{self.MYSQL_HOST}:{self.MYSQL_PORT}/{self.MYSQL_DATABASE}"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
