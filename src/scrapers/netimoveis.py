"""Netimóveis scraper (Playwright)."""

import logging
import re
import time
from urllib.parse import urljoin, urlparse, parse_qs, urlencode, urlunparse

from src.config.settings import get_settings
from src.domain.listing import Listing
from src.scrapers.base import BaseScraper
from src.scrapers.browser_client import browser_page

logger = logging.getLogger(__name__)

PRICE_PATTERN = re.compile(r"R\$\s*([\d.]+)")


class NetimoveisScraper(BaseScraper):
    """Scraper for netimoveis.com using Playwright."""

    site_id = "netimoveis"

    def scrape(self) -> list[Listing]:
        settings = get_settings()
        listings: list[Listing] = []
        seen_ids: set[str] = set()

        with browser_page() as page:
            for page_num in range(1, self.max_pages + 1):
                url = self._page_url(page_num)
                try:
                    page.goto(url, wait_until="domcontentloaded", timeout=60000)
                    page.wait_for_selector(
                        ".card-imovel", state="attached", timeout=30000
                    )
                    time.sleep(2)
                    self._wait_for_card_content(page)
                except Exception as exc:
                    logger.warning("Netimóveis page %s failed: %s", page_num, exc)
                    break

                page_listings = self._parse_cards(page)
                if not page_listings:
                    break

                for listing in page_listings:
                    if listing.external_id not in seen_ids:
                        seen_ids.add(listing.external_id)
                        listings.append(listing)

                time.sleep(settings.scrape_delay_seconds)

        logger.info("Netimóveis: %s listings", len(listings))
        return listings

    def _wait_for_card_content(self, page) -> None:
        """Wait until cards have price text loaded."""
        for _ in range(10):
            cards = page.query_selector_all(".card-imovel")
            for card in cards[:3]:
                text = card.inner_text()
                if "R$" in text and len(text) > 20:
                    return
            time.sleep(1)

    def _page_url(self, page_num: int) -> str:
        parsed = urlparse(self.base_url)
        query = parse_qs(parsed.query)
        query["pagina"] = [str(page_num)]
        new_query = urlencode(query, doseq=True)
        return urlunparse(parsed._replace(query=new_query))

    def _parse_cards(self, page) -> list[Listing]:
        listings: list[Listing] = []
        cards = page.query_selector_all(".card-imovel")

        for card in cards:
            link_el = card.query_selector(
                "a[href*='imovel'], a[href*='detalhe'], a[href*='locacao']"
            )
            if not link_el:
                link_el = card.query_selector("a[href^='/']")
            if not link_el:
                continue

            href = link_el.get_attribute("href") or ""
            if not href or href == "#" or href.startswith("javascript"):
                continue

            full_url = urljoin("https://www.netimoveis.com", href)
            external_id = self._extract_id(full_url, card)
            text = card.inner_text()
            price = self._extract_price(text)
            if price is None:
                continue

            location = self._extract_location(text)
            bedrooms, area = self._extract_details(text)

            listings.append(
                Listing(
                    source=self.site_id,
                    external_id=external_id,
                    link=full_url,
                    rent_price=price,
                    location=location,
                    bedrooms=bedrooms,
                    area_m2=area,
                    title=text[:150],
                )
            )

        return listings

    def _extract_id(self, url: str, card) -> str:
        match = re.search(r"/(\d{5,})", url)
        if match:
            return match.group(1)
        data_id = card.get_attribute("data-id")
        if data_id:
            return data_id
        return str(hash(url) % 10**10)

    def _extract_price(self, text: str) -> float | None:
        matches = PRICE_PATTERN.findall(text)
        if not matches:
            return None
        try:
            return float(matches[0].replace(".", ""))
        except ValueError:
            return None

    def _extract_location(self, text: str) -> str:
        for line in text.split("\n"):
            if "Salvador" in line or "/" in line:
                return line.strip()[:150]
        return text[:100]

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
