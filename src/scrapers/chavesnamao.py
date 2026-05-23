"""Chaves na Mão scraper (HTTP + BeautifulSoup)."""

import logging
import re
import time
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from src.config.settings import get_settings
from src.domain.listing import Listing
from src.scrapers.base import BaseScraper
from src.scrapers.http_client import create_http_client

logger = logging.getLogger(__name__)

ID_PATTERN = re.compile(r"/id-(\d+)/?")
PRICE_PATTERN = re.compile(r"R\$\s*([\d.]+)")


class ChavesNaMaoScraper(BaseScraper):
    """Scraper for chavesnamao.com.br."""

    site_id = "chavesnamao"

    def scrape(self) -> list[Listing]:
        settings = get_settings()
        listings: list[Listing] = []
        seen_ids: set[str] = set()

        with create_http_client() as client:
            for page_num in range(1, self.max_pages + 1):
                url = self._page_url(page_num)
                try:
                    response = client.get(url)
                    response.raise_for_status()
                except Exception as exc:
                    logger.warning("Chaves na Mão page %s failed: %s", page_num, exc)
                    break

                page_listings = self._parse_page(response.text)
                if not page_listings:
                    break

                new_on_page = 0
                for listing in page_listings:
                    if listing.external_id not in seen_ids:
                        seen_ids.add(listing.external_id)
                        listings.append(listing)
                        new_on_page += 1

                if new_on_page == 0:
                    logger.info(
                        "Chaves na Mão: página %s sem IDs novos, parando paginação",
                        page_num,
                    )
                    break

                time.sleep(settings.scrape_delay_seconds)

        logger.info("Chaves na Mão: %s listings", len(listings))
        return listings

    def _page_url(self, page: int) -> str:
        base = self.base_url
        if page <= 1:
            return base
        sep = "&" if "?" in base else "?"
        return f"{base}{sep}pagina={page}"

    def _parse_page(self, html: str) -> list[Listing]:
        soup = BeautifulSoup(html, "lxml")
        listings: list[Listing] = []

        for link in soup.select('a[href*="/imovel/"]'):
            href = link.get("href", "")
            match = ID_PATTERN.search(href)
            if not match:
                continue

            external_id = match.group(1)
            full_url = urljoin("https://www.chavesnamao.com.br", href)
            card_text = link.get_text(" ", strip=True)
            parent = link.find_parent(["article", "div", "li"])
            if parent:
                card_text = parent.get_text(" ", strip=True)

            price = self._extract_price(card_text)
            if price is None:
                continue

            location = self._extract_location(card_text)
            bedrooms, area = self._extract_details(card_text)

            listings.append(
                Listing(
                    source=self.site_id,
                    external_id=external_id,
                    link=full_url.split("?")[0],
                    rent_price=price,
                    location=location,
                    bedrooms=bedrooms,
                    area_m2=area,
                    title=link.get_text(strip=True)[:200],
                )
            )

        return self._dedupe_by_id(listings)

    def _dedupe_by_id(self, listings: list[Listing]) -> list[Listing]:
        seen: dict[str, Listing] = {}
        for item in listings:
            seen[item.external_id] = item
        return list(seen.values())

    def _extract_price(self, text: str) -> float | None:
        matches = PRICE_PATTERN.findall(text)
        if not matches:
            return None
        try:
            return float(matches[0].replace(".", ""))
        except ValueError:
            return None

    def _extract_location(self, text: str) -> str:
        if "Salvador" in text:
            parts = text.split("Salvador")
            return parts[0][-80:].strip() + "Salvador" + (parts[1][:30] if len(parts) > 1 else "")
        return text[:120]

    def _extract_details(self, text: str) -> tuple[int | None, float | None]:
        bedrooms = None
        area = None
        bed_match = re.search(r"(\d+)\s*(?:quarto|qt)", text, re.I)
        if bed_match:
            bedrooms = int(bed_match.group(1))
        area_match = re.search(r"(\d+)\s*m", text, re.I)
        if area_match:
            area = float(area_match.group(1))
        return bedrooms, area
