"""Configuration helpers for tgcli."""

from __future__ import annotations

import os
import tomllib
from pathlib import Path
from typing import Any

ENV_BOT_TOKEN = "TGCLI_BOT_TOKEN"
DEFAULT_CONFIG_PATH = Path.home() / ".config" / "tgcli" / "config.toml"


class ConfigError(RuntimeError):
    """Raised when tgcli configuration is missing or invalid."""


def get_config_path(config_path: Path | None = None) -> Path:
    """Return config path, allowing override for testing."""
    return config_path or DEFAULT_CONFIG_PATH


def _token_from_env() -> str | None:
    token = os.getenv(ENV_BOT_TOKEN)
    if token is None:
        return None
    token = token.strip()
    return token or None


def _token_from_file(config_path: Path) -> str | None:
    if not config_path.exists():
        return None

    try:
        payload: dict[str, Any] = tomllib.loads(config_path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as exc:
        raise ConfigError(f"Invalid TOML in config file: {config_path}") from exc

    bot_section = payload.get("bot")
    if not isinstance(bot_section, dict):
        return None

    token = bot_section.get("token")
    if not isinstance(token, str):
        return None

    token = token.strip()
    return token or None


def resolve_bot_token(config_path: Path | None = None) -> str:
    """
    Resolve bot token from env first, then config file.

    Raises:
        ConfigError: if token is not configured.
    """
    token = _token_from_env()
    if token:
        return token

    selected_path = get_config_path(config_path)
    token = _token_from_file(selected_path)
    if token:
        return token

    raise ConfigError(
        "Bot token is not configured. Set TGCLI_BOT_TOKEN or run "
        "'tgcli config set-token <TOKEN>'."
    )


def write_bot_token(token: str, config_path: Path | None = None) -> Path:
    """Persist bot token to config file and return the file path."""
    cleaned_token = token.strip()
    if not cleaned_token:
        raise ConfigError("Token cannot be empty.")

    selected_path = get_config_path(config_path)
    selected_path.parent.mkdir(parents=True, exist_ok=True)

    escaped = cleaned_token.replace("\\", "\\\\").replace('"', '\\"')
    content = f"[bot]\ntoken = \"{escaped}\"\n"
    selected_path.write_text(content, encoding="utf-8")
    return selected_path

