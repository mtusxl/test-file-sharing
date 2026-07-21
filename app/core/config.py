import os
from urllib.parse import quote_plus

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=os.path.join(os.path.dirname(__file__), "..", "..", ".env"),
        case_sensitive=False,
        extra="ignore",
    )

    # Database
    POSTGRES_USER: str = Field(...)
    POSTGRES_PASSWORD: str = Field(...)
    POSTGRES_DB: str = Field(...)
    POSTGRES_HOST: str = Field(default="localhost")
    POSTGRES_PORT: int = Field(default=5432)

    # Redis
    REDIS_URL: str = Field(...)

    # External API
    EXTERNAL_API_BASE_URL: str = Field(...)
    CANDIDATE_ID: str = Field(...)

    # Application
    APP_NAME: str = Field(default="File Downloader Service")
    DEBUG: bool = Field(default=True)
    SECRET_KEY: str = Field(...)

    # Download settings
    MAX_FILES_PER_REQUEST: int = Field(default=3)
    MAX_RETRIES: int = Field(default=5)
    RETRY_AFTER_DEFAULT: int = Field(default=60)

    # Media
    MEDIA_DIR: str = Field(default="media")

    @property
    def database_url(self) -> str:
        """Get database URL with properly encoded password"""
        password = quote_plus(self.POSTGRES_PASSWORD)
        return (
            f"postgresql+asyncpg://{self.POSTGRES_USER}:{password}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )


settings = Settings()
