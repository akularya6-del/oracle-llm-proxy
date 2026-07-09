from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class DatabaseSettings(BaseSettings):
    DATABASE_URL: str
    DATABASE_URL_SYNC: str
    pool_size: int = 10
    max_overflow: int = 20

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


class ModelSettings(BaseSettings):
    BEDROCK_API_KEY: str
    BEDROCK_PROXY_URL: str = "http://localhost:8080/v1"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


class ToolSettings(BaseSettings):
    TAVILY_API_KEY: str
    FIRECRAWL_API_KEY: str | None = None

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


class AppSettings(BaseSettings):
    ORACLE_DATA_DIR: str = "/oracle-data"
    LOG_LEVEL: str = "INFO"
    ENVIRONMENT: str = "development"

    LANGSMITH_TRACING: bool = False
    LANGSMITH_API_KEY: str | None = None

    MAX_SESSION_COST_USD: float = 5.0
    WARN_SESSION_COST_USD: float = 3.0

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


class Settings(BaseSettings):
    db: DatabaseSettings = DatabaseSettings()  # type: ignore
    models: ModelSettings = ModelSettings()  # type: ignore
    tools: ToolSettings = ToolSettings()  # type: ignore
    app: AppSettings = AppSettings()


@lru_cache
def get_settings() -> Settings:
    return Settings()


# Model complexity scoring constants
COMPLEXITY_SONNET_THRESHOLD = 8
COMPLEXITY_R1_THRESHOLD = 5
