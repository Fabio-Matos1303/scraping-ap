"""Repository for idempotent listing persistence."""

import json
from dataclasses import dataclass
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from src.db.models import ListingRecord, get_session
from src.domain.listing import Listing


@dataclass
class UpsertResult:
    """Result of upserting a listing into the database."""

    record: ListingRecord
    is_new: bool
    price_dropped: bool
    should_notify: bool


class ListingRepository:
    """Handles idempotent CRUD for property listings."""

    def __init__(self, session: Session | None = None) -> None:
        self._session = session or get_session()
        self._owns_session = session is None

    def close(self) -> None:
        """Close the session if owned by this repository."""
        if self._owns_session:
            self._session.close()

    def upsert(self, listing: Listing) -> UpsertResult:
        """
        Insert or update a listing. Returns notification flags.

        Notifies when: new listing, or price dropped vs last capture.
        """
        now = datetime.now(timezone.utc)
        existing = self._session.get(ListingRecord, listing.id_anuncio)

        extra = {
            "bedrooms": listing.bedrooms,
            "area_m2": listing.area_m2,
            "property_type": listing.property_type,
            "title": listing.title,
            "condo_fee": listing.condo_fee,
            **listing.extra,
        }

        if existing is None:
            record = ListingRecord(
                id_anuncio=listing.id_anuncio,
                link_anuncio=listing.link,
                status_moradia=listing.status,
                valor_aluguel=listing.rent_price,
                localizacao=listing.location,
                data_primeira_captura=now,
                data_ultima_atualizacao=now,
                valor_anterior=None,
                notificado=False,
                bairro_prioritario=listing.bairro_prioritario,
                bairro_detectado=listing.bairro_detectado,
                outras_informacoes=json.dumps(extra, ensure_ascii=False),
                fonte=listing.source,
                miss_count=0,
            )
            self._session.add(record)
            self._session.commit()
            return UpsertResult(
                record=record, is_new=True, price_dropped=False, should_notify=True
            )

        price_dropped = listing.rent_price < existing.valor_aluguel
        should_notify = price_dropped

        if price_dropped:
            existing.valor_anterior = existing.valor_aluguel
            existing.notificado = False

        existing.link_anuncio = listing.link
        existing.status_moradia = listing.status
        existing.valor_aluguel = listing.rent_price
        existing.localizacao = listing.location
        existing.data_ultima_atualizacao = now
        existing.bairro_prioritario = listing.bairro_prioritario
        existing.bairro_detectado = listing.bairro_detectado
        existing.outras_informacoes = json.dumps(extra, ensure_ascii=False)
        existing.fonte = listing.source
        existing.miss_count = 0

        self._session.commit()
        return UpsertResult(
            record=existing,
            is_new=False,
            price_dropped=price_dropped,
            should_notify=should_notify,
        )

    def mark_notified(self, id_anuncio: str) -> None:
        """Mark a listing as notified."""
        record = self._session.get(ListingRecord, id_anuncio)
        if record:
            record.notificado = True
            self._session.commit()

    def increment_misses(self, source: str | None = None) -> None:
        """Increment miss count for listings not seen in current scrape."""
        query = self._session.query(ListingRecord).filter(
            ListingRecord.status_moradia == "disponivel"
        )
        if source:
            query = query.filter(ListingRecord.fonte == source)
        for record in query.all():
            record.miss_count += 1
        self._session.commit()

    def mark_unavailable_stale(self, max_misses: int) -> int:
        """Mark listings as unavailable after too many misses."""
        count = 0
        records = (
            self._session.query(ListingRecord)
            .filter(
                ListingRecord.status_moradia == "disponivel",
                ListingRecord.miss_count >= max_misses,
            )
            .all()
        )
        for record in records:
            record.status_moradia = "indisponivel"
            count += 1
        self._session.commit()
        return count

    def reset_misses_for_source(self, source: str, seen_ids: set[str]) -> None:
        """Reset miss count for listings seen in current scrape."""
        records = (
            self._session.query(ListingRecord)
            .filter(ListingRecord.fonte == source)
            .all()
        )
        for record in records:
            if record.id_anuncio in seen_ids:
                record.miss_count = 0
            elif record.status_moradia == "disponivel":
                record.miss_count += 1
        self._session.commit()
