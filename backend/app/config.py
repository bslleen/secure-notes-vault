import sys

from pydantic import ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central place for all configuration. Values are loaded from environment
    variables (or a local .env file) instead of being hardcoded, so secrets
    never end up committed to git and behavior can differ between dev/prod
    without touching code."""

    app_name: str = "Secure Notes Vault"
    app_env: str = "development"
    database_url: str = "sqlite:///./vault.db"

    # No frontend exists yet — this is a placeholder for local dev
    # (Vite's default port). Update to the real deployed frontend origin
    # once one exists. Never "*": this app uses cookie auth, and browsers
    # refuse "*" combined with credentialed requests anyway (see app/main.py).
    frontend_origin: str = "http://localhost:5173"

    # Signs auth tokens/sessions (used starting next phase). No default:
    # a fallback key here would silently make every deployment that forgot
    # to set one share the same forgeable secret.
    secret_key: str

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


def load_settings() -> Settings:
    try:
        return Settings()
    except ValidationError as exc:
        missing = [str(err["loc"][0]) for err in exc.errors() if err["type"] == "missing"]
        if not missing:
            raise
        sys.exit(
            "Missing required environment variable(s): "
            f"{', '.join(name.upper() for name in missing)}.\n"
            "Copy backend/.env.example to backend/.env and fill in real values."
        )


settings = load_settings()
