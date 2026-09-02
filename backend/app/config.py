from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central place for all configuration. Values are loaded from environment
    variables (or a local .env file) instead of being hardcoded, so secrets
    never end up committed to git and behavior can differ between dev/prod
    without touching code."""

    app_name: str = "Secure Notes Vault"
    app_env: str = "development"
    database_url: str = "sqlite:///./vault.db"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


settings = Settings()
