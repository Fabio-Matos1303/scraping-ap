"""Price filter for listings."""

from src.config.settings import get_settings
from src.domain.listing import Listing


def is_within_price_limit(listing: Listing, max_price: float | None = None) -> bool:
    """
    Check if listing rent is within the configured maximum.

    Args:
        listing: Normalized listing to validate.
        max_price: Optional override for max rent price.

    Returns:
        True if rent_price <= max_price.
    """
    limit = max_price if max_price is not None else get_settings().max_rent_price
    return listing.rent_price > 0 and listing.rent_price <= limit
