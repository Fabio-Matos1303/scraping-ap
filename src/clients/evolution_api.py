"""Evolution API client for WhatsApp notifications."""

import logging
import unicodedata

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from src.config.settings import get_settings

logger = logging.getLogger(__name__)


def _normalize_name(text: str) -> str:
    """Lowercase and strip accents for group name matching."""
    normalized = unicodedata.normalize("NFKD", text)
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii")
    return ascii_text.lower().strip()


class EvolutionApiClient:
    """HTTP client for Evolution API WhatsApp integration."""

    def __init__(self) -> None:
        settings = get_settings()
        self._base_url = settings.evolution_api_url.rstrip("/")
        self._api_key = settings.evolution_api_key
        self._instance = settings.evolution_instance
        self._group_name = settings.whatsapp_group_name.strip()
        self._target = settings.whatsapp_target.strip()
        self._resolved_target: str | None = None

    @property
    def is_configured(self) -> bool:
        """Return True if API credentials and destination are set."""
        return bool(
            self._base_url
            and self._instance
            and (self._group_name or self._target)
        )

    def _headers(self) -> dict[str, str]:
        return {"apikey": self._api_key, "Content-Type": "application/json"}

    def fetch_groups(self) -> list[dict]:
        """
        Fetch all WhatsApp groups for the connected instance.

        Returns:
            List of group dicts with id/jid and subject/name.
        """
        url = f"{self._base_url}/group/fetchAllGroups/{self._instance}"
        with httpx.Client(timeout=120.0) as client:
            response = client.get(
                url,
                headers=self._headers(),
                params={"getParticipants": "false"},
            )
            response.raise_for_status()
            data = response.json()

        if isinstance(data, list):
            return data
        if isinstance(data, dict):
            for key in ("groups", "data", "response"):
                value = data.get(key)
                if isinstance(value, list):
                    return value
        return []

    def resolve_recipient(self) -> str:
        """
        Resolve destination: group JID by name, direct JID, or phone number.

        Returns:
            Recipient identifier for the Evolution API `number` field.

        Raises:
            ValueError: If group name not found or no target configured.
        """
        if self._resolved_target:
            return self._resolved_target

        if self._group_name:
            jid = self._find_group_jid(self._group_name)
            if jid:
                self._resolved_target = jid
                logger.info("WhatsApp grupo '%s' -> %s", self._group_name, jid)
                return jid
            raise ValueError(
                f"Grupo WhatsApp '{self._group_name}' não encontrado. "
                "Rode: python -m src.main list-groups"
            )

        if self._target.endswith("@g.us"):
            self._resolved_target = self._target
            return self._target

        if self._target:
            self._resolved_target = self._target
            return self._target

        raise ValueError(
            "Destino WhatsApp não configurado. "
            "Defina WHATSAPP_GROUP_NAME ou WHATSAPP_TARGET no .env"
        )

    def _find_group_jid(self, group_name: str) -> str | None:
        """Find group JID by exact or partial name match."""
        needle = _normalize_name(group_name)
        groups = self.fetch_groups()

        exact: str | None = None
        partial: str | None = None

        for group in groups:
            if not isinstance(group, dict):
                continue
            subject = group.get("subject") or group.get("name") or ""
            jid = group.get("id") or group.get("jid") or ""
            if not subject or not jid:
                continue

            normalized = _normalize_name(subject)
            if normalized == needle:
                exact = jid
                break
            if needle in normalized and partial is None:
                partial = jid

        return exact or partial

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def send_text(self, message: str) -> dict:
        """
        Send a text message via Evolution API.

        Args:
            message: Message body to send.

        Returns:
            API response as dict.

        Raises:
            httpx.HTTPError: On request failure after retries.
            ValueError: If recipient cannot be resolved.
        """
        recipient = self.resolve_recipient()
        url = f"{self._base_url}/message/sendText/{self._instance}"
        payload = {
            "number": recipient,
            "text": message,
        }

        with httpx.Client(timeout=30.0) as client:
            response = client.post(url, json=payload, headers=self._headers())
            if response.status_code >= 400:
                detail = response.text
                if "SessionError" in detail and recipient.endswith("@g.us"):
                    raise ValueError(
                        "Falha ao enviar para grupo WhatsApp (SessionError). "
                        "Atualize Evolution para v2.3.4+: "
                        "cd docker/evolution && docker compose pull && docker compose up -d. "
                        "Reconecte QR se necessário. Detalhe: "
                        + detail[:200]
                    )
            response.raise_for_status()
            logger.info("WhatsApp message sent to %s", recipient)
            return response.json()
