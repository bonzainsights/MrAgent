"""Configuration loading, saving, and management for MrAgent."""

from __future__ import annotations

import copy
import os
from pathlib import Path
from typing import Any

import keyring

from mragent.config.defaults import (
    APP_DIR,
    CONFIG_FILE,
    DEFAULT_CONFIG,
    HISTORY_DB,
    JOBS_DB,
    LOGS_DIR,
    PROVIDER_META,
    SESSIONS_DIR,
)

# Use tomllib (3.11+) with toml fallback for writing
try:
    import tomllib
except ImportError:
    import tomli as tomllib  # type: ignore[no-redef]

try:
    import tomli_w
except ImportError:
    tomli_w = None  # type: ignore[assignment]


KEYRING_SERVICE = "mragent"


def _deep_merge(base: dict, override: dict) -> dict:
    """Deep merge override into base, returning new dict."""
    result = copy.deepcopy(base)
    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = copy.deepcopy(value)
    return result


class Settings:
    """Manages MrAgent configuration with file and environment variable support."""

    def __init__(self, config_path: Path | None = None):
        self.config_path = config_path or CONFIG_FILE
        self._config: dict[str, Any] = {}
        self._ensure_dirs()
        self.load()

    def _ensure_dirs(self) -> None:
        """Create application directories if they don't exist."""
        for d in [APP_DIR, LOGS_DIR, SESSIONS_DIR]:
            d.mkdir(parents=True, exist_ok=True)

    def load(self) -> None:
        """Load configuration from file, merging with defaults."""
        if self.config_path.exists():
            with open(self.config_path, "rb") as f:
                file_config = tomllib.load(f)
            self._config = _deep_merge(DEFAULT_CONFIG, file_config)
        else:
            self._config = copy.deepcopy(DEFAULT_CONFIG)

    def save(self) -> None:
        """Save current configuration to TOML file."""
        self.config_path.parent.mkdir(parents=True, exist_ok=True)

        # Manual TOML writing since tomli_w may not be available
        lines = self._dict_to_toml(self._config)
        with open(self.config_path, "w") as f:
            f.write(lines)

    def _dict_to_toml(self, d: dict, prefix: str = "") -> str:
        """Convert dict to TOML string format."""
        lines: list[str] = []
        simple_keys: list[str] = []
        table_keys: list[str] = []

        for key in d:
            if isinstance(d[key], dict):
                table_keys.append(key)
            else:
                simple_keys.append(key)

        # Write simple key-value pairs first
        for key in simple_keys:
            value = d[key]
            lines.append(f"{key} = {self._toml_value(value)}")

        if simple_keys and table_keys:
            lines.append("")

        # Write tables
        for key in table_keys:
            full_key = f"{prefix}.{key}" if prefix else key
            lines.append(f"[{full_key}]")
            sub_lines = self._dict_to_toml(d[key], prefix=full_key)
            lines.append(sub_lines)
            lines.append("")

        return "\n".join(lines)

    @staticmethod
    def _toml_value(value: Any) -> str:
        """Convert a Python value to TOML representation."""
        if isinstance(value, bool):
            return "true" if value else "false"
        elif isinstance(value, str):
            return f'"{value}"'
        elif isinstance(value, (int, float)):
            return str(value)
        elif isinstance(value, list):
            items = ", ".join(
                f'"{v}"' if isinstance(v, str) else str(v) for v in value
            )
            return f"[{items}]"
        return f'"{value}"'

    def get(self, *keys: str, default: Any = None) -> Any:
        """Get a nested config value. Usage: settings.get('general', 'theme')"""
        result = self._config
        for key in keys:
            if isinstance(result, dict) and key in result:
                result = result[key]
            else:
                return default
        return result

    def set(self, *keys_and_value: Any) -> None:
        """Set a nested config value. Usage: settings.set('general', 'theme', 'dark')"""
        if len(keys_and_value) < 2:
            raise ValueError("Need at least one key and a value")

        keys = keys_and_value[:-1]
        value = keys_and_value[-1]

        target = self._config
        for key in keys[:-1]:
            if key not in target:
                target[key] = {}
            target = target[key]
        target[keys[-1]] = value

    @property
    def config(self) -> dict[str, Any]:
        """Return full config dict."""
        return self._config

    # ── API Key Management ──────────────────────────────────────────────

    def get_api_key(self, provider_name: str) -> str:
        """Get API key for a provider. Checks: env var → keyring → config file."""
        meta = PROVIDER_META.get(provider_name, {})

        # 1. Check environment variable
        env_var = meta.get("env_var", "")
        if env_var:
            env_value = os.environ.get(env_var, "")
            if env_value:
                return env_value

        # 2. Check keyring (secure storage)
        try:
            stored = keyring.get_password(KEYRING_SERVICE, provider_name)
            if stored:
                return stored
        except Exception:
            pass

        # 3. Check config file (least preferred)
        config_key = self.get("providers", provider_name, "api_key", default="")
        return config_key or ""

    def set_api_key(self, provider_name: str, api_key: str) -> None:
        """Store API key securely in keyring."""
        try:
            keyring.set_password(KEYRING_SERVICE, provider_name, api_key)
        except Exception:
            # Fallback: store in config (less secure)
            self.set("providers", provider_name, "api_key", api_key)
            self.save()

    def has_api_key(self, provider_name: str) -> bool:
        """Check if a provider has an API key configured."""
        return bool(self.get_api_key(provider_name))

    def get_provider_base_url(self, provider_name: str) -> str:
        """Get the base URL for a provider."""
        return self.get("providers", provider_name, "base_url", default="")

    def is_provider_configured(self, provider_name: str) -> bool:
        """Check if a provider is ready to use."""
        meta = PROVIDER_META.get(provider_name, {})
        if not meta.get("requires_api_key", True):
            return True
        return self.has_api_key(provider_name)

    # ── Paths ───────────────────────────────────────────────────────────

    @property
    def app_dir(self) -> Path:
        return APP_DIR

    @property
    def history_db_path(self) -> Path:
        return HISTORY_DB

    @property
    def jobs_db_path(self) -> Path:
        return JOBS_DB

    @property
    def logs_dir(self) -> Path:
        return LOGS_DIR


# Global settings instance (lazy-loaded)
_settings: Settings | None = None


def get_settings() -> Settings:
    """Get or create the global Settings instance."""
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings
