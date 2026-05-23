"""Tests for price filter."""

from src.domain.listing import Listing
from src.filters.price import is_within_price_limit


def test_within_limit() -> None:
    listing = Listing(
        source="test",
        external_id="1",
        link="https://example.com",
        rent_price=2000,
        location="Salvador",
    )
    assert is_within_price_limit(listing, max_price=2000) is True


def test_above_limit() -> None:
    listing = Listing(
        source="test",
        external_id="2",
        link="https://example.com",
        rent_price=2500,
        location="Salvador",
    )
    assert is_within_price_limit(listing, max_price=2000) is False


def test_zero_price_rejected() -> None:
    listing = Listing(
        source="test",
        external_id="3",
        link="https://example.com",
        rent_price=0,
        location="Salvador",
    )
    assert is_within_price_limit(listing, max_price=2000) is False
