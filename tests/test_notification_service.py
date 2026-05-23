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


def test_scrape_started_single_site() -> None:
    message = NotificationService().format_scrape_started(["chavesnamao"])
    assert "Busca iniciada" in message
    assert "Chaves na Mão" in message


def test_scrape_started_multiple_sites() -> None:
    message = NotificationService().format_scrape_started(
        ["chavesnamao", "olx"]
    )
    assert "Consultando 2 portais" in message
    assert "Chaves na Mão" in message
    assert "OLX" in message


def test_no_listings_message() -> None:
    message = NotificationService().format_no_listings("quintoandar")
    assert "QuintoAndar" in message
    assert "nenhum imóvel encontrado" in message.lower()


def test_scrape_summary_message() -> None:
    message = NotificationService().format_scrape_summary(
        [
            {"site": "olx", "scraped": 50, "saved": 47, "notified": 0},
            {"site": "zapimoveis", "scraped": 9, "saved": 9, "notified": 1},
            {"site": "quintoandar", "error": "timeout"},
        ]
    )
    assert "Busca concluída" in message
    assert "OLX" in message
    assert "0 novos" in message
    assert "1 novo" in message
    assert "falhou" in message
    assert "Novos anúncios nesta rodada: 1" in message
