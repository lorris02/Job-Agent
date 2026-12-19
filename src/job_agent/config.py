from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """App settings loaded from environment variables and the .env file."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    jsearch_api_key: SecretStr
    adzuna_app_id: str
    adzuna_app_key: SecretStr
    database_url: SecretStr
    anthropic_api_key: SecretStr
