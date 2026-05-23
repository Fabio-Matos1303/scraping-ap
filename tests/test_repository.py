"""Tests for listing repository idempotency."""

import os
import tempfile
from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.db.models import Base, ListingRecord
from src.db.repository import ListingRepository
from src.domain.listing import Listing


@pytest.fixture
def repo() -> ListingRepository:
    """Create an in-memory repository for tests."""
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    engine = create_engine(f"sqlite:///{path}")
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine)()
    repository = ListingRepository(session=session)
    yield repository
    session.close()
    Path(path).unlink(missing_ok=True)


def test_insert_new_listing(repo: ListingRepository) -> None:
    listing = Listing(
        source="chavesnamao",
        external_id="123",
        link="https://example.com/imovel/123",
        rent_price=1500,
        location="Ondina, Salvador",
    )
    result = repo.upsert(listing)
    assert result.is_new is True
    assert result.should_notify is True
    assert result.record.valor_aluguel == 1500


def test_duplicate_no_notify(repo: ListingRepository) -> None:
    listing = Listing(
        source="chavesnamao",
        external_id="123",
        link="https://example.com/imovel/123",
        rent_price=1500,
        location="Ondina, Salvador",
    )
    repo.upsert(listing)
    result = repo.upsert(listing)
    assert result.is_new is False
    assert result.should_notify is False


def test_price_drop_notifies(repo: ListingRepository) -> None:
    listing = Listing(
        source="chavesnamao",
        external_id="456",
        link="https://example.com/imovel/456",
        rent_price=1800,
        location="Barra, Salvador",
    )
    repo.upsert(listing)
    listing.rent_price = 1600
    result = repo.upsert(listing)
    assert result.price_dropped is True
    assert result.should_notify is True
    assert result.record.valor_anterior == 1800
