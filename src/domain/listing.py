"""Domain model for normalized property listings."""

from dataclasses import dataclass, field
from typing import Any


@dataclass
class Listing:
    """Normalized listing from any source portal."""

    source: str
    external_id: str
    link: str
    rent_price: float
    location: str
    status: str = "disponivel"
    bedrooms: int | None = None
    area_m2: float | None = None
    property_type: str = "apartamento"
    title: str = ""
    condo_fee: float | None = None
    bairro_prioritario: bool = False
    bairro_detectado: str | None = None
    extra: dict[str, Any] = field(default_factory=dict)

    @property
    def id_anuncio(self) -> str:
        """Unique listing identifier across all sources."""
        return f"{self.source}:{self.external_id}"

    def searchable_text(self) -> str:
        """Combined text used for neighborhood detection."""
        parts = [self.location, self.title]
        if self.extra.get("description"):
            parts.append(str(self.extra["description"]))
        return " ".join(p for p in parts if p)
