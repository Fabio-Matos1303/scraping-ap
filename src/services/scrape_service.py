"""Orchestrates scraping, filtering, persistence and notifications."""

import logging

from src.config.settings import get_settings
from src.db.repository import ListingRepository
from src.domain.listing import Listing
from src.filters.price import is_within_price_limit
from src.scrapers import SCRAPERS, get_scraper
from src.services.notification_service import NotificationService
from src.tags.neighborhood import NeighborhoodTagger

logger = logging.getLogger(__name__)


class ScrapeService:
    """Runs scrapers and processes listings end-to-end."""

    def __init__(self) -> None:
        self._tagger = NeighborhoodTagger()
        self._notifier = NotificationService()
        self._settings = get_settings()

    def run_site(
        self,
        site_id: str,
        dry_run: bool = False,
        *,
        notify_start: bool = False,
        notify_summary: bool = False,
    ) -> dict:
        """
        Scrape a single site and process all listings.

        Returns:
            Summary dict with counts.
        """
        if notify_start and not dry_run:
            self._notifier.notify_scrape_started([site_id])

        scraper = get_scraper(site_id)
        repo = ListingRepository()

        try:
            raw_listings = scraper.scrape()
        except Exception as exc:
            logger.error("Scraper %s failed: %s", site_id, exc)
            repo.close()
            return {"site": site_id, "error": str(exc), "scraped": 0}

        if len(raw_listings) == 0 and not dry_run:
            self._notifier.notify_no_listings(site_id)

        seen_ids: set[str] = set()
        stats = {
            "site": site_id,
            "scraped": len(raw_listings),
            "saved": 0,
            "notified": 0,
            "skipped_price": 0,
        }

        for raw in raw_listings:
            listing = self._tagger.tag(raw)

            if not is_within_price_limit(listing):
                stats["skipped_price"] += 1
                continue

            seen_ids.add(listing.id_anuncio)
            result = repo.upsert(listing)
            stats["saved"] += 1

            if dry_run:
                continue

            if result.should_notify:
                if self._notifier.notify_if_needed(result):
                    repo.mark_notified(result.record.id_anuncio)
                    stats["notified"] += 1

        repo.reset_misses_for_source(site_id, seen_ids)
        stale = repo.mark_unavailable_stale(self._settings.unavailable_after_misses)
        stats["marked_unavailable"] = stale
        repo.close()

        logger.info("Site %s done: %s", site_id, stats)
        if notify_summary and not dry_run:
            self._notifier.notify_scrape_finished([stats])
        return stats

    def run_all(self, site_ids: list[str] | None = None, dry_run: bool = False) -> list[dict]:
        """Run scrapers for all or selected sites."""
        targets = site_ids or list(SCRAPERS.keys())
        if not dry_run:
            self._notifier.notify_scrape_started(targets)
        results = []
        for site_id in targets:
            results.append(self.run_site(site_id, dry_run=dry_run))
        if not dry_run:
            self._notifier.notify_scrape_finished(results)
        return results

    def process_listings(
        self, listings: list[Listing], source: str, dry_run: bool = False
    ) -> dict:
        """Process pre-fetched listings (for testing)."""
        repo = ListingRepository()
        stats = {"saved": 0, "notified": 0}
        seen_ids: set[str] = set()

        for raw in listings:
            listing = self._tagger.tag(raw)
            if not is_within_price_limit(listing):
                continue
            seen_ids.add(listing.id_anuncio)
            result = repo.upsert(listing)
            stats["saved"] += 1
            if not dry_run and result.should_notify:
                if self._notifier.notify_if_needed(result):
                    repo.mark_notified(result.record.id_anuncio)
                    stats["notified"] += 1

        repo.reset_misses_for_source(source, seen_ids)
        repo.close()
        return stats
