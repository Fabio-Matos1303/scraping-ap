"""Load YAML configuration files."""

from pathlib import Path
from typing import Any

import yaml

from src.config.settings import PROJECT_ROOT


def load_yaml(path: Path) -> dict[str, Any]:
    """Load a YAML file and return its contents as a dict."""
    with path.open(encoding="utf-8") as file:
        return yaml.safe_load(file) or {}


def load_sites_config() -> dict[str, Any]:
    """Load site definitions from config/sites.yaml."""
    return load_yaml(PROJECT_ROOT / "config" / "sites.yaml")


def load_locations_config() -> dict[str, Any]:
    """Load priority neighborhoods from config/locations.yaml."""
    return load_yaml(PROJECT_ROOT / "config" / "locations.yaml")
