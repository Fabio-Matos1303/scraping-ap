"""Tests for notification message formatting."""

from src.db.models import ListingRecord
from src.services.notification_service import NotificationService


def test_priority_message_format() -> None:
    record = ListingRecord(
        id_anuncio="qa:1",
        link_anuncio="https://quintoandar.com.br/imovel/1",
        valor_aluguel=1500.0,
        localizacao="Rua X, Ondina, Salvador",
        bairro_prioritario=True,
        bairro_detectado="Ondina",
        fonte="quintoandar",
        outras_informacoes='{"bedrooms": 2, "area_m2": 55}',
    )
    message = NotificationService().format_message(record)
    assert "⭐ BAIRRO PRIORITÁRIO" in message
    assert "Ondina" in message
    assert "quintoandar" in message


def test_standard_message_format() -> None:
    record = ListingRecord(
        id_anuncio="cn:2",
        link_anuncio="https://chavesnamao.com.br/imovel/2",
        valor_aluguel=1200.0,
        localizacao="Matatu, Salvador",
        bairro_prioritario=False,
        fonte="chavesnamao",
        outras_informacoes="{}",
    )
    message = NotificationService().format_message(record)
    assert "Novo imóvel" in message
    assert "⭐" not in message
