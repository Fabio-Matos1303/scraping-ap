"""QuintoAndar scraper (JSON-LD from HTML)."""

import json
import logging
import re
from src.domain.listing import Listing
from src.scrapers.base import BaseScraper
from src.scrapers.http_client import create_http_client

logger = logging.getLogger(__name__)


class QuintoAndarScraper(BaseScraper):
    """Scraper for quintoandar.com.br using JSON-LD embedded in HTML."""

    site_id = "quintoandar"

    def scrape(self) -> list[Listing]:
        listings: list[Listing] = []

        with create_http_client() as client:
            try:
                response = client.get(self.base_url)
                response.raise_for_status()
            except Exception as exc:
                logger.error("QuintoAndar fetch failed: %s", exc)
                return []

            listings = self._parse_json_ld(response.text)

        logger.info("QuintoAndar: %s listings", len(listings))
        return listings

    def _parse_json_ld(self, html: str) -> list[Listing]:
        pattern = re.compile(
            r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>',
            re.DOTALL | re.IGNORECASE,
        )
        listings: list[Listing] = []
        seen: set[str] = set()

        for match in pattern.finditer(html):
            try:
                data = json.loads(match.group(1).strip())
            except json.JSONDecodeError:
                continue

            items = data if isinstance(data, list) else [data]
            for item in items:
                if item.get("@type") not in ("Apartment", "House", "Product"):
                    continue
                listing = self._item_to_listing(item)
                if listing and listing.external_id not in seen:
                    seen.add(listing.external_id)
                    listings.append(listing)

        return listings

    def _item_to_listing(self, item: dict) -> Listing | None:
        url = item.get("url", "")
        external_id = self._extract_id(url)
        if not external_id:
            return None

        price = self._extract_price(item)
        if price is None:
            return None

        address = item.get("address", "")
        if isinstance(address, dict):
            address = address.get("streetAddress", "") or str(address)

        bedrooms = item.get("numberOfBedrooms") or item.get("numberOfRooms")
        area = item.get("floorSize")
        if isinstance(area, dict):
            area = area.get("value")

        return Listing(
            source=self.site_id,
            external_id=external_id,
            link=url if url.startswith("http") else f"https://www.quintoandar.com.br{url}",
            rent_price=price,
            location=str(address),
            bedrooms=int(bedrooms) if bedrooms else None,
            area_m2=float(area) if area else None,
            title=item.get("name", ""),
            extra={"description": item.get("description", "")},
        )

    def _extract_id(self, url: str) -> str | None:
        match = re.search(r"/imovel/(\d+)/", url)
        return match.group(1) if match else None

    def _extract_price(self, item: dict) -> float | None:
        action = item.get("potentialAction", {})
        if isinstance(action, dict) and action.get("price"):
            return float(action["price"])
        offers = item.get("offers", {})
        if isinstance(offers, dict) and offers.get("price"):
            return float(offers["price"])
        return None
