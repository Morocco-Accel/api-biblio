from functools import lru_cache
from pathlib import Path
from urllib.parse import quote_plus

from pydantic_settings import BaseSettings, SettingsConfigDict

# Anchored to the project root so the lookup doesn't depend on the working directory.
ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    """Application settings, loaded from environment variables and the root .env file."""

    model_config = SettingsConfigDict(env_file=ENV_FILE, extra="ignore")

    MYSQL_HOST: str
    MYSQL_USER: str
    MYSQL_DATABASE: str
    SECRET_KEY: str
    MYSQL_PORT: int = 3306
    MYSQL_PASSWORD: str = ""
    # Set to true for hosted MySQL that requires TLS (e.g. Aiven). Off for the local server.
    MYSQL_SSL: bool = False
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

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
