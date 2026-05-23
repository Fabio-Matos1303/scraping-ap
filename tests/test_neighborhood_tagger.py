"""Tests for priority neighborhood tagger."""

from src.domain.listing import Listing
from src.tags.neighborhood import NeighborhoodTagger


def test_detects_priority_neighborhood() -> None:
    tagger = NeighborhoodTagger(neighborhoods=["Ondina", "Barra"])
    listing = Listing(
        source="test",
        external_id="1",
        link="https://example.com",
        rent_price=1500,
        location="Rua das Flores, Ondina, Salvador",
    )
    tagged = tagger.tag(listing)
    assert tagged.bairro_prioritario is True
    assert tagged.bairro_detectado == "Ondina"


def test_no_match_still_tags_false() -> None:
    tagger = NeighborhoodTagger(neighborhoods=["Ondina"])
    listing = Listing(
        source="test",
        external_id="2",
        link="https://example.com",
        rent_price=1200,
        location="Matatu, Salvador",
    )
    tagged = tagger.tag(listing)
    assert tagged.bairro_prioritario is False
    assert tagged.bairro_detectado is None


def test_accent_insensitive_match() -> None:
    tagger = NeighborhoodTagger(neighborhoods=["Federação"])
    listing = Listing(
        source="test",
        external_id="3",
        link="https://example.com",
        rent_price=1800,
        location="Rua X, Federacao, Salvador",
    )
    tagged = tagger.tag(listing)
    assert tagged.bairro_prioritario is True
    assert tagged.bairro_detectado == "Federação"
