"""OLX scraper (Playwright)."""

import logging
import re
import time

from src.config.settings import get_settings
from src.domain.listing import Listing
from src.scrapers.base import BaseScraper
from src.scrapers.browser_client import browser_page

logger = logging.getLogger(__name__)

PRICE_PATTERN = re.compile(r"R\$\s*([\d.\s]+)")


class OlxScraper(BaseScraper):
    """Scraper for olx.com.br using Playwright."""

    site_id = "olx"

    def scrape(self) -> list[Listing]:
        settings = get_settings()
        listings: list[Listing] = []
        seen_ids: set[str] = set()

        with browser_page() as page:
            try:
                page.goto(self.base_url, wait_until="domcontentloaded", timeout=90000)
                time.sleep(3)
                self._scroll_page(page, settings.scrape_delay_seconds)
            except Exception as exc:
                logger.error("OLX load failed: %s", exc)
                return []

            page_listings = self._parse_listings(page)
            for listing in page_listings:
                if listing.external_id not in seen_ids:
                    seen_ids.add(listing.external_id)
                    listings.append(listing)

        logger.info("OLX: %s listings", len(listings))
        return listings

    def _card_text(self, link) -> str:
        """Get text from listing card container including price."""
        try:
            return link.evaluate(
                """el => {
                    let node = el.parentElement;
                    for (let i = 0; i < 8 && node; i++) {
                        const text = node.innerText || '';
                        if (text.includes('R$')) return text;
                        node = node.parentElement;
                    }
                    const card = el.closest('li, section, article');
                    return card ? card.innerText : el.innerText;
                }"""
            )
        except Exception:
            return link.inner_text()

    def _scroll_page(self, page, delay: float) -> None:
        for _ in range(3):
            page.evaluate("window.scrollBy(0, window.innerHeight)")
            time.sleep(delay)

    def _parse_listings(self, page) -> list[Listing]:
        listings: list[Listing] = []
        selectors = [
            "a[data-testid='adcard-link']",
            "a[href*='/imoveis/']",
            "section ol li a",
        ]

        links = []
        for selector in selectors:
            links = page.query_selector_all(selector)
            if links:
                break

        for link in links:
            href = link.get_attribute("href") or ""
            if "olx.com.br" not in href:
                continue
            if "/imoveis/" not in href and "/imovel" not in href:
                continue

            full_url = href if href.startswith("http") else f"https://www.olx.com.br{href}"
            external_id = self._extract_id(full_url)
            if not external_id:
                continue

            text = self._card_text(link)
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
        match = re.search(r"-(\d{8,})(?:\?|$)", url)
        if match:
            return match.group(1)
        match = re.search(r"/(\d{8,})", url)
        return match.group(1) if match else None

    def _extract_price(self, text: str) -> float | None:
        match = PRICE_PATTERN.search(text)
        if not match:
            return None
        raw = match.group(1).replace(".", "").replace(" ", "").strip()
        try:
            return float(raw)
        except ValueError:
            return None

    def _extract_location(self, text: str) -> str:
        lines = [line.strip() for line in text.split("\n") if line.strip()]
        for line in lines:
            if "Salvador" in line or " - " in line:
                return line[:150]
        return lines[-1][:100] if lines else ""

    def _dedupe(self, listings: list[Listing]) -> list[Listing]:
        seen: dict[str, Listing] = {}
        for item in listings:
            seen[item.external_id] = item
        return list(seen.values())
