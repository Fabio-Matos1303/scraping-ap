"""CLI entry point for the property monitor."""

import argparse
import logging
import subprocess
import sys

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger

from src.config.settings import get_settings
from src.scrapers import SCRAPERS
from src.services.notification_service import NotificationService
from src.services.scrape_service import ScrapeService

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


def cmd_scrape(args: argparse.Namespace) -> int:
    """Run scraping for one or all sites."""
    service = ScrapeService()
    if args.site:
        results = [
            service.run_site(
                args.site,
                dry_run=args.dry_run,
                notify_start=True,
                notify_summary=True,
            )
        ]
    else:
        results = service.run_all(dry_run=args.dry_run)

    for result in results:
        print(result)
    return 0


def cmd_notify_test(_args: argparse.Namespace) -> int:
    """Send a test WhatsApp notification."""
    from src.db.models import ListingRecord

    notifier = NotificationService()
    record = ListingRecord(
        id_anuncio="test:1",
        link_anuncio="https://example.com/imovel/1",
        valor_aluguel=1500.0,
        localizacao="Rua Teste, Ondina, Salvador",
        bairro_prioritario=True,
        bairro_detectado="Ondina",
        fonte="teste",
        outras_informacoes='{"bedrooms": 2, "area_m2": 55}',
    )
    from src.db.repository import UpsertResult

    result = UpsertResult(
        record=record, is_new=True, price_dropped=False, should_notify=True
    )
    message = notifier.format_message(record)
    print("Message preview:\n", message)

    if notifier.notify_if_needed(result):
        print("Notification sent.")
    else:
        print("Notification not sent (check Evolution API config in .env).")
    return 0


def cmd_list_groups(_args: argparse.Namespace) -> int:
    """List WhatsApp groups available for the connected instance."""
    from src.clients.evolution_api import EvolutionApiClient

    client = EvolutionApiClient()
    if not client.is_configured:
        print("Configure EVOLUTION_* e WHATSAPP_GROUP_NAME no .env")
        return 1

    print("Buscando grupos (pode demorar ~1 min)...")
    groups = client.fetch_groups()
    if not groups:
        print("Nenhum grupo encontrado. Instância conectada?")
        return 1

    print(f"\n{len(groups)} grupo(s):\n")
    for group in sorted(
        groups,
        key=lambda g: (g.get("subject") or g.get("name") or "").lower(),
    ):
        if not isinstance(group, dict):
            continue
        name = group.get("subject") or group.get("name") or "(sem nome)"
        jid = group.get("id") or group.get("jid") or ""
        print(f"  {name}")
        print(f"    JID: {jid}\n")

    settings = get_settings()
    if settings.whatsapp_group_name:
        try:
            jid = client.resolve_recipient()
            print(f"Grupo configurado '{settings.whatsapp_group_name}' -> {jid}")
        except ValueError as exc:
            print(f"AVISO: {exc}")
            return 1
    return 0


def cmd_setup(_args: argparse.Namespace) -> int:
    """Install Playwright browsers required for Netimóveis, OLX and Zap."""
    print("Instalando Chromium do Playwright (pode demorar alguns minutos)...")
    result = subprocess.run(
        [sys.executable, "-m", "playwright", "install", "chromium"],
        check=False,
    )
    if result.returncode == 0:
        print("OK. Teste com: python -m src.main scrape --site olx --dry-run")
        return 0
    print("Falha na instalação. Tente manualmente: playwright install chromium")
    return result.returncode


def cmd_scheduler(_args: argparse.Namespace) -> int:
    """Run scheduled scraping 4 times per day."""
    service = ScrapeService()
    scheduler = BlockingScheduler()

    def job() -> None:
        logger.info("Scheduled scrape starting")
        service.run_all()

    for hour in (7, 13, 18, 21):
        scheduler.add_job(job, CronTrigger(hour=hour, minute=0), id=f"scrape_{hour}")

    logger.info("Scheduler started. Runs at 07:00, 13:00, 18:00, 21:00")
    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        logger.info("Scheduler stopped")
    return 0


def main() -> int:
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Monitor de imóveis para aluguel em Salvador"
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    scrape_parser = subparsers.add_parser("scrape", help="Run scrapers")
    scrape_parser.add_argument(
        "--site",
        choices=list(SCRAPERS.keys()),
        help="Scrape a single site (default: all)",
    )
    scrape_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Scrape and save without sending notifications",
    )
    scrape_parser.set_defaults(func=cmd_scrape)

    notify_parser = subparsers.add_parser(
        "notify-test", help="Send test WhatsApp notification"
    )
    notify_parser.set_defaults(func=cmd_notify_test)

    setup_parser = subparsers.add_parser(
        "setup", help="Install Playwright Chromium browser"
    )
    setup_parser.set_defaults(func=cmd_setup)

    groups_parser = subparsers.add_parser(
        "list-groups", help="List WhatsApp groups for the instance"
    )
    groups_parser.set_defaults(func=cmd_list_groups)

    sched_parser = subparsers.add_parser(
        "run-scheduler", help="Run scheduler (4x daily)"
    )
    sched_parser.set_defaults(func=cmd_scheduler)

    args = parser.parse_args()
    get_settings()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
