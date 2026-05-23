"""Zap Imóveis scraper (Playwright)."""

import logging
import re
import time

from src.config.settings import get_settings
from src.domain.listing import Listing
from src.scrapers.base import BaseScraper
from src.scrapers.browser_client import browser_page

logger = logging.getLogger(__name__)

PRICE_PATTERN = re.compile(r"R\$\s*([\d.]+)")


class ZapImoveisScraper(BaseScraper):
    """Scraper for zapimoveis.com.br using Playwright."""

    site_id = "zapimoveis"

    def scrape(self) -> list[Listing]:
        settings = get_settings()
        listings: list[Listing] = []
        seen_ids: set[str] = set()

        with browser_page() as page:
            try:
                page.goto(self.base_url, wait_until="domcontentloaded", timeout=90000)
                time.sleep(4)
                self._scroll_page(page, settings.scrape_delay_seconds)
            except Exception as exc:
                logger.error("Zap Imóveis load failed: %s", exc)
                return []

            page_listings = self._parse_listings(page)
            for listing in page_listings:
                if listing.external_id not in seen_ids:
                    seen_ids.add(listing.external_id)
                    listings.append(listing)

        logger.info("Zap Imóveis: %s listings", len(listings))
        return listings

    def _scroll_page(self, page, delay: float) -> None:
        for _ in range(4):
            page.evaluate("window.scrollBy(0, window.innerHeight)")
            time.sleep(delay)

    def _parse_listings(self, page) -> list[Listing]:
        listings: list[Listing] = []
        selectors = [
            "a[data-testid='listing-card-link']",
            "a[href*='/imovel/']",
            "article a[href]",
        ]

        links = []
        for selector in selectors:
            links = page.query_selector_all(selector)
            if len(links) > 3:
                break

        for link in links:
            href = link.get_attribute("href") or ""
            if "/imovel/" not in href and "zapimoveis" not in href:
                continue

            full_url = href if href.startswith("http") else f"https://www.zapimoveis.com.br{href}"
            external_id = self._extract_id(full_url)
            if not external_id:
                continue

            text = link.inner_text()
            price = self._extract_price(text)
            if price is None:
                continue

            listings.append(
                Listing(
                    source=self.site_id,
                    external_id=external_id,
                    link=full_url.split("?")[0],
                    rent_price=price,
                    location=self._extract_location(text),
                    title=text[:150],
                )
            )

        return self._dedupe(listings)

    def _extract_id(self, url: str) -> str | None:
        match = re.search(r"id-(\d+)", url)
        if match:
            return match.group(1)
        match = re.search(r"/(\d{6,})", url)
        return match.group(1) if match else None

    def _extract_price(self, text: str) -> float | None:
        matches = PRICE_PATTERN.findall(text)
        if not matches:
            return None
        try:
            return float(matches[0].replace(".", ""))
        except ValueError:
            return None

    def _extract_location(self, text: str) -> str:
        lines = [line.strip() for line in text.split("\n") if line.strip()]
        for line in lines:
            if "Salvador" in line:
                return line[:150]
        return lines[-1][:100] if lines else ""

    def _dedupe(self, listings: list[Listing]) -> list[Listing]:
        seen: dict[str, Listing] = {}
        for item in listings:
            seen[item.external_id] = item
        return list(seen.values())
