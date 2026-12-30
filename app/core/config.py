from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "SupportFlow AI"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False

    DATABASE_URL: str
    SECRET_KEY: str

    DB_POOL_SIZE: int = 10
    DB_MAX_OVERFLOW: int = 20
    DB_POOL_TIMEOUT_SECONDS: int = 30
    DB_POOL_RECYCLE_SECONDS: int = 1800

    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    DEEPSEEK_API_KEY: str | None = None
    DEEPSEEK_BASE_URL: str = "https://api.deepseek.com"
    DEEPSEEK_MODEL: str = "deepseek-flash"
    DEEPSEEK_TIMEOUT_SECONDS: float = 30.0

    SILICONFLOW_API_KEY: str | None = None
    SILICONFLOW_BASE_URL: str = "https://api.siliconflow.cn/v1"
    SILICONFLOW_EMBEDDING_MODEL: str = "BAAI/bge-m3"
    SILICONFLOW_EMBEDDING_DIMENSIONS: int = 1024
    SILICONFLOW_EMBEDDING_BATCH_SIZE: int = 32
    SILICONFLOW_TIMEOUT_SECONDS: float = 30.0

    @field_validator("SECRET_KEY")
    @classmethod
    def validate_secret_key(cls, value: str) -> str:
        secret = value.strip()

        if len(secret) < 32:
            raise ValueError("SECRET_KEY must contain at least 32 characters")

        normalized = secret.casefold()

        placeholders = {
            "secret",
            "your-secret",
            "your-secret-key",
            "change-me",
            "changeme",
            "replace-me",
            "replace-with-a-random-secret-key",
        }

        if normalized in placeholders or any(
            marker in normalized
            for marker in ("replace-with-", "your-secret", "change-me")
        ):
            raise ValueError("SECRET_KEY must not use a placeholder value")

        return secret

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()