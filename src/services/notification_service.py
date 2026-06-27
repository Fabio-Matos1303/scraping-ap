"""Notification service for new listings and price drops."""

import logging
from datetime import datetime
from zoneinfo import ZoneInfo

from src.clients.evolution_api import EvolutionApiClient
from src.config.loader import load_sites_config
from src.config.settings import get_settings
from src.db.models import ListingRecord
from src.db.repository import UpsertResult

logger = logging.getLogger(__name__)

_BRAZIL_TZ = ZoneInfo("America/Sao_Paulo")


def site_display_name(site_id: str) -> str:
    """Return human-readable site name from config/sites.yaml."""
    sites = load_sites_config().get("sites", {})
    entry = sites.get(site_id, {})
    if isinstance(entry, dict):
        name = entry.get("name")
        if name:
            return str(name)
    return site_id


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

    def format_scrape_started(self, site_ids: list[str]) -> str:
        """Build WhatsApp message when a scrape run begins."""
        now = datetime.now(_BRAZIL_TZ).strftime("%d/%m/%Y %H:%M")
        names = [site_display_name(site_id) for site_id in site_ids]
        if len(names) == 1:
            return f"🤖 Busca iniciada ({now})\n\nPortal: {names[0]}"
        site_lines = "\n".join(f"• {name}" for name in names)
        return (
            f"🤖 Busca iniciada ({now})\n\n"
            f"Consultando {len(names)} portais:\n{site_lines}"
        )

    def format_no_listings(self, site_id: str) -> str:
        """Build WhatsApp message when a site returns zero listings."""
        name = site_display_name(site_id)
        limit = get_settings().max_rent_price
        price_str = f"R$ {limit:,.0f}".replace(",", ".")
        return (
            f"ℹ️ {name}: nenhum imóvel encontrado nesta rodada.\n\n"
            "Pode ser instabilidade do site, mudança de layout ou "
            f"ausência de anúncios no filtro (≤ {price_str}, Salvador)."
        )

    def format_scrape_summary(self, results: list[dict]) -> str:
        """Build per-portal summary after a scrape run."""
        now = datetime.now(_BRAZIL_TZ).strftime("%d/%m/%Y %H:%M")
        lines = [f"✅ Busca concluída ({now})", ""]
        total_new = 0
        failures = 0

        for result in results:
            site_id = str(result.get("site", "?"))
            name = site_display_name(site_id)

            if result.get("error"):
                failures += 1
                error = str(result["error"])[:120]
                lines.append(f"❌ {name}: falhou — {error}")
                continue

            scraped = int(result.get("scraped", 0))
            saved = int(result.get("saved", 0))
            notified = int(result.get("notified", 0))
            total_new += notified

            if scraped == 0:
                lines.append(f"⚠️ {name}: 0 imóveis (não acessou ou site vazio)")
            elif notified > 0:
                lines.append(f"• {name}: {saved} no filtro · {notified} novo(s)")
            else:
                lines.append(f"• {name}: {saved} no filtro · OK, 0 novos")

        lines.append("")
        if failures:
            lines.append(f"Portais com falha: {failures}.")
        lines.append(f"Novos anúncios nesta rodada: {total_new}.")
        return "\n".join(lines)

    def send_inform(self, message: str) -> bool:
        """
        Send a status message (scrape start, empty site, etc.).

        Returns:
            True if the message was sent.
        """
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
            logger.error("Failed to send status notification: %s", exc)
            return False

    def notify_scrape_started(self, site_ids: list[str]) -> bool:
        """Notify that scraping has started for the given sites."""
        if not site_ids:
            return False
        return self.send_inform(self.format_scrape_started(site_ids))

    def notify_no_listings(self, site_id: str) -> bool:
        """Notify that a site returned no listings in the current run."""
        return self.send_inform(self.format_no_listings(site_id))

    def notify_scrape_finished(self, results: list[dict]) -> bool:
        """Notify per-portal scrape results (access OK, counts, new listings)."""
        if not results:
            return False
        return self.send_inform(self.format_scrape_summary(results))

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
        return self.send_inform(message)
