"""Priority neighborhood detection for notification highlighting."""

from unidecode import unidecode

from src.config.loader import load_locations_config
from src.domain.listing import Listing


def _normalize(text: str) -> str:
    """Lowercase and strip accents for fuzzy matching."""
    return unidecode(text).lower()


class NeighborhoodTagger:
    """Detects if a listing mentions a priority neighborhood."""

    def __init__(self, neighborhoods: list[str] | None = None) -> None:
        config = load_locations_config()
        raw = neighborhoods or config.get("priority_neighborhoods", [])
        self._neighborhoods = [
            (name, _normalize(name)) for name in raw if name
        ]

    def tag(self, listing: Listing) -> Listing:
        """
        Set bairro_prioritario and bairro_detectado on the listing.

        Does not exclude listings — only tags for message highlighting.
        """
        text = _normalize(listing.searchable_text())
        for original, normalized in self._neighborhoods:
            if normalized in text:
                listing.bairro_prioritario = True
                listing.bairro_detectado = original
                return listing
        listing.bairro_prioritario = False
        listing.bairro_detectado = None
        return listing

    def tag_many(self, listings: list[Listing]) -> list[Listing]:
        """Tag multiple listings."""
        return [self.tag(item) for item in listings]
