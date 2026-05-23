"""Scraper registry."""

from src.scrapers.base import BaseScraper
from src.scrapers.chavesnamao import ChavesNaMaoScraper
from src.scrapers.netimoveis import NetimoveisScraper
from src.scrapers.olx import OlxScraper
from src.scrapers.quintoandar import QuintoAndarScraper
from src.scrapers.zapimoveis import ZapImoveisScraper

SCRAPERS: dict[str, type[BaseScraper]] = {
    "chavesnamao": ChavesNaMaoScraper,
    "quintoandar": QuintoAndarScraper,
    "netimoveis": NetimoveisScraper,
    "olx": OlxScraper,
    "zapimoveis": ZapImoveisScraper,
}


def get_scraper(site_id: str, **kwargs) -> BaseScraper:
    """Instantiate a scraper by site id."""
    if site_id not in SCRAPERS:
        raise ValueError(f"Unknown site: {site_id}. Available: {list(SCRAPERS)}")
    return SCRAPERS[site_id](**kwargs)
