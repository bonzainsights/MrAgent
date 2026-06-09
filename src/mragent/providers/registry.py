"""Provider registry — factory and management for all LLM providers."""

from __future__ import annotations

from typing import Any

from mragent.config.defaults import PROVIDER_META
from mragent.config.settings import get_settings
from mragent.providers.base import BaseProvider, ModelInfo
from mragent.tui.menus import MenuItem, arrow_select


# Provider class mapping (lazy imports to avoid loading unused SDKs)
PROVIDER_CLASSES = {
    "ollama": "mragent.providers.ollama:OllamaProvider",
    "nvidia": "mragent.providers.nvidia:NvidiaProvider",
    "openrouter": "mragent.providers.openrouter:OpenRouterProvider",
    "openai": "mragent.providers.openai_provider:OpenAIProvider",
    "anthropic": "mragent.providers.anthropic_provider:AnthropicProvider",
    "grok": "mragent.providers.grok:GrokProvider",
    "qwen": "mragent.providers.qwen:QwenProvider",
}

# Provider display order
PROVIDER_ORDER = ["ollama", "nvidia", "openrouter", "openai", "anthropic", "grok", "qwen"]


def _import_provider_class(path: str) -> type:
    """Dynamically import a provider class from a dotted path."""
    module_path, class_name = path.rsplit(":", 1)
    import importlib
    module = importlib.import_module(module_path)
    return getattr(module, class_name)


class ProviderRegistry:
    """Manages all available LLM providers."""

    def __init__(self) -> None:
        self._settings = get_settings()
        self._providers: dict[str, BaseProvider] = {}
        self._active_provider: BaseProvider | None = None
        self._active_model: str = ""

    def get_provider(self, name: str) -> BaseProvider:
        """Get or create a provider by name."""
        if name not in self._providers:
            if name not in PROVIDER_CLASSES:
                raise ValueError(f"Unknown provider: {name}")

            cls = _import_provider_class(PROVIDER_CLASSES[name])
            api_key = self._settings.get_api_key(name)
            base_url = self._settings.get_provider_base_url(name)
            self._providers[name] = cls(api_key=api_key, base_url=base_url)

        return self._providers[name]

    def get_available_providers(self) -> list[dict[str, Any]]:
        """Get list of all providers with their configuration status."""
        result = []
        for name in PROVIDER_ORDER:
            meta = PROVIDER_META.get(name, {})
            configured = self._settings.is_provider_configured(name)
            result.append({
                "name": name,
                "display_name": meta.get("display_name", name),
                "description": meta.get("description", ""),
                "requires_api_key": meta.get("requires_api_key", True),
                "free_tier": meta.get("free_tier", False),
                "configured": configured,
                "setup_url": meta.get("setup_url", ""),
            })
        return result

    async def select_provider_interactive(self) -> str | None:
        """Show arrow-key menu to select a provider."""
        providers = self.get_available_providers()
        items = []
        for p in providers:
            if p["configured"]:
                status = "Connected" if not p["requires_api_key"] else "API Key Set"
                status_ok = True
            else:
                status = "No API Key"
                status_ok = False

            items.append(MenuItem(
                label=p["display_name"],
                value=p["name"],
                detail=p["description"][:40] if p.get("description") else "",
                status=status,
                status_ok=status_ok,
                enabled=True,  # Allow selecting unconfigured to set up
            ))

        return await arrow_select("Select Provider", items)

    async def select_model_interactive(self, provider_name: str) -> str | None:
        """Show arrow-key menu to select a model from a provider."""
        provider = self.get_provider(provider_name)
        models = await provider.list_models()

        if not models:
            return None

        items = []
        for m in models:
            items.append(MenuItem(
                label=m.name,
                value=m.id,
                detail=f"CTX: {m.format_context()}  OUT: {m.format_output()}",
                status=m.format_price(),
                status_ok=m.is_free,
            ))

        display_name = PROVIDER_META.get(provider_name, {}).get("display_name", provider_name)
        return await arrow_select(
            f"Select Model ({display_name})",
            items,
            hint="↑↓ Navigate  ⏎ Select  / Search  b Back",
        )

    def set_active(self, provider_name: str, model: str) -> None:
        """Set the active provider and model."""
        self._active_provider = self.get_provider(provider_name)
        self._active_model = model

        # Persist as default
        self._settings.set("general", "default_provider", provider_name)
        self._settings.set("general", "default_model", model)
        self._settings.save()

    @property
    def active_provider(self) -> BaseProvider | None:
        """Get the active provider."""
        return self._active_provider

    @property
    def active_model(self) -> str:
        """Get the active model ID."""
        return self._active_model

    @property
    def active_provider_name(self) -> str:
        """Get the active provider name."""
        if self._active_provider:
            return self._active_provider.name
        return ""

    @property
    def active_display_name(self) -> str:
        """Get the active provider display name."""
        if self._active_provider:
            return self._active_provider.display_name
        return ""

    def load_defaults(self) -> bool:
        """Load default provider/model from config. Returns True if successful."""
        provider_name = self._settings.get("general", "default_provider", default="")
        model = self._settings.get("general", "default_model", default="")

        if provider_name and model and self._settings.is_provider_configured(provider_name):
            try:
                self._active_provider = self.get_provider(provider_name)
                self._active_model = model
                return True
            except Exception:
                pass
        return False

    def setup_api_key(self, provider_name: str, api_key: str) -> None:
        """Store an API key for a provider."""
        self._settings.set_api_key(provider_name, api_key)
        # Clear cached provider so it gets recreated with new key
        self._providers.pop(provider_name, None)
