"""Playwright browser client for JS-heavy sites."""

import logging
from contextlib import contextmanager
from typing import Generator

from playwright.sync_api import Browser, Error as PlaywrightError, Page, sync_playwright

from src.config.settings import get_settings
from src.scrapers.http_client import DEFAULT_HEADERS

logger = logging.getLogger(__name__)

PLAYWRIGHT_SETUP_HINT = (
    "Execute: python -m src.main setup\n"
    "Ou: playwright install chromium"
)


@contextmanager
def browser_page() -> Generator[Page, None, None]:
    """
    Context manager yielding a Playwright page with default settings.

    Yields:
        Configured Playwright Page instance.
    """
    settings = get_settings()
    with sync_playwright() as playwright:
        try:
            browser: Browser = playwright.chromium.launch(
                headless=settings.playwright_headless
            )
        except PlaywrightError as exc:
            if "Executable doesn't exist" in str(exc):
                logger.error("%s\n%s", exc, PLAYWRIGHT_SETUP_HINT)
            raise RuntimeError(PLAYWRIGHT_SETUP_HINT) from exc
        context = browser.new_context(
            user_agent=DEFAULT_HEADERS["User-Agent"],
            locale="pt-BR",
        )
        page = context.new_page()
        try:
            yield page
        finally:
            context.close()
            browser.close()
