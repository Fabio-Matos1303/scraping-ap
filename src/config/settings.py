"""Application settings loaded from environment variables."""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Runtime configuration for the scraper application."""

    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str = f"sqlite:///{PROJECT_ROOT / 'data' / 'listings.db'}"
    evolution_api_url: str = "http://localhost:8080"
    evolution_api_key: str = ""
    evolution_instance: str = ""
    whatsapp_target: str = ""
    whatsapp_group_name: str = ""
    scrape_delay_seconds: float = 2.0
    max_pages_per_site: int = 10
    playwright_headless: bool = True
    max_rent_price: float = 2000.0
    unavailable_after_misses: int = 3

    @property
    def config_dir(self) -> Path:
        return PROJECT_ROOT / "config"

    @property
    def data_dir(self) -> Path:
        path = PROJECT_ROOT / "data"
        path.mkdir(parents=True, exist_ok=True)
        return path


def get_settings() -> Settings:
    """Return application settings singleton."""
    return Settings()
