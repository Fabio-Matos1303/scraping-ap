"""Base scraper interface."""

from abc import ABC, abstractmethod

from src.config.loader import load_sites_config
from src.domain.listing import Listing


class BaseScraper(ABC):
    """Abstract base for portal-specific scrapers."""

    site_id: str = ""

    def __init__(self) -> None:
        sites = load_sites_config().get("sites", {})
        self._config = sites.get(self.site_id, {})

    @property
    def name(self) -> str:
        return self._config.get("name", self.site_id)

    @property
    def base_url(self) -> str:
        return self._config.get("url", "")

    @property
    def max_pages(self) -> int:
        return self._config.get("max_pages", 10)

    @abstractmethod
    def scrape(self) -> list[Listing]:
        """Scrape listings from the portal."""
        ...
