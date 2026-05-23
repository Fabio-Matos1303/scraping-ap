"""Notification service for new listings and price drops."""

import logging

from src.clients.evolution_api import EvolutionApiClient
from src.db.models import ListingRecord
from src.db.repository import UpsertResult

logger = logging.getLogger(__name__)


class NotificationService:
    """Formats and sends WhatsApp notifications via Evolution API."""

    def __init__(self, client: EvolutionApiClient | None = None) -> None:
        self._client = client or EvolutionApiClient()

    def format_message(self, record: ListingRecord, price_dropped: bool = False) -> str:
        """
        Build WhatsApp message for a listing.

        Priority neighborhoods get highlighted prefix.
        """
        extra = record.get_extra()
        bedrooms = extra.get("bedrooms")
        area = extra.get("area_m2")
        source_name = record.fonte or "desconhecido"

        details_parts = []
        if bedrooms:
            details_parts.append(f"{bedrooms} quarto(s)")
        if area:
            details_parts.append(f"{area:.0f}m²")
        details = " · ".join(details_parts) if details_parts else ""

        price_str = f"R$ {record.valor_aluguel:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

        if record.bairro_prioritario and record.bairro_detectado:
            header = f"⭐ BAIRRO PRIORITÁRIO — {record.bairro_detectado}"
            if price_dropped:
                header = f"📉 PREÇO CAIU · {header}"
            lines = [
                header,
                "",
                f"{price_str}" + (f" · {details}" if details else ""),
                record.localizacao or "Localização não informada",
                f"Fonte: {source_name}",
                record.link_anuncio,
            ]
        else:
            header = "📉 Preço caiu!" if price_dropped else "Novo imóvel"
            lines = [
                f"{header} — {price_str}",
                "",
            ]
            if details:
                lines.append(details)
            lines.extend(
                [
                    record.localizacao or "Localização não informada",
                    f"Fonte: {source_name}",
                    record.link_anuncio,
                ]
            )

        if price_dropped and record.valor_anterior:
            old_price = (
                f"R$ {record.valor_anterior:,.2f}".replace(",", "X")
                .replace(".", ",")
                .replace("X", ".")
            )
            lines.insert(2, f"Antes: {old_price}")

        return "\n".join(lines)

    def notify_if_needed(self, result: UpsertResult) -> bool:
        """
        Send notification for new listing or price drop.

        Returns:
            True if notification was sent.
        """
        if not result.should_notify:
            return False

        if result.is_new and result.record.notificado:
            return False

        message = self.format_message(
            result.record,
            price_dropped=result.price_dropped,
        )

        if not self._client.is_configured:
            logger.warning(
                "Evolution API not configured. Would send:\n%s", message
            )
            return False

        try:
            self._client.send_text(message)
            return True
        except ValueError as exc:
            logger.error("%s", exc)
            print(f"\nERRO: {exc}\n")
            return False
        except Exception as exc:
            logger.error("Failed to send notification: %s", exc)
            return False
