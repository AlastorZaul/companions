from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuration lue depuis l'environnement (préfixe FWC_) ou un fichier .env."""

    model_config = SettingsConfigDict(env_prefix="FWC_", env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./fortunes_weave.db"
    anthropic_api_key: str | None = None
    anthropic_model: str = "claude-sonnet-5-5"
    # Origines autorisées à appeler l'API depuis un navigateur (le front Angular en local)
    cors_origins: list[str] = ["http://localhost:4200", "http://127.0.0.1:4200"]


settings = Settings()
