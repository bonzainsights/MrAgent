"""Configuration loading, saving, and management for MrAgent."""

from __future__ import annotations

import copy
import os
from pathlib import Path
from typing import Any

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


SECRETS_FILE = APP_DIR / ".secrets.toml"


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
        self._secrets: dict[str, str] = {}
        self._ensure_dirs()
        self.load()
        self._load_secrets()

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

    # ── Secrets File ─────────────────────────────────────────────────────

    def _load_secrets(self) -> None:
        """Load API keys from the local secrets file."""
        if SECRETS_FILE.exists():
            try:
                with open(SECRETS_FILE, "rb") as f:
                    data = tomllib.load(f)
                self._secrets = {k: str(v) for k, v in data.items() if v}
            except Exception:
                self._secrets = {}

    def _save_secrets(self) -> None:
        """Save API keys to the local secrets file with restricted permissions."""
        SECRETS_FILE.parent.mkdir(parents=True, exist_ok=True)
        lines = [f'{k} = "{v}"' for k, v in self._secrets.items() if v]
        SECRETS_FILE.write_text("\n".join(lines) + "\n")
        # Restrict file permissions — owner read/write only (chmod 600)
        SECRETS_FILE.chmod(0o600)

    # ── API Key Management ──────────────────────────────────────────────

    def get_api_key(self, provider_name: str) -> str:
        """Get API key for a provider. Checks: env var → secrets file → config file."""
        meta = PROVIDER_META.get(provider_name, {})

        # 1. Check environment variable
        env_var = meta.get("env_var", "")
        if env_var:
            env_value = os.environ.get(env_var, "")
            if env_value:
                return env_value

        # 2. Check secrets file (secure local storage)
        if provider_name in self._secrets and self._secrets[provider_name]:
            return self._secrets[provider_name]

        # 3. Check config file (least preferred)
        config_key = self.get("providers", provider_name, "api_key", default="")
        return config_key or ""

    def set_api_key(self, provider_name: str, api_key: str) -> None:
        """Store API key in the local secrets file."""
        self._secrets[provider_name] = api_key
        self._save_secrets()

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
