"""xAI / Grok provider."""

from __future__ import annotations

from mragent.providers.base import ModelInfo
from mragent.providers.openai_compat import OpenAICompatibleProvider


class GrokProvider(OpenAICompatibleProvider):
    """xAI Grok provider — OpenAI-compatible API."""

    name = "grok"
    display_name = "xAI / Grok"
    requires_api_key = True
    base_url = "https://api.x.ai/v1"

    default_models = [
        ModelInfo(id="grok-3", name="Grok 3", provider="grok",
                  context_window=131072, max_output_tokens=8192,
                  input_price_per_mtok=3.00, output_price_per_mtok=15.00,
                  supports_tools=True),
        ModelInfo(id="grok-3-mini", name="Grok 3 Mini", provider="grok",
                  context_window=131072, max_output_tokens=8192,
                  input_price_per_mtok=0.30, output_price_per_mtok=0.50,
                  supports_tools=True),
        ModelInfo(id="grok-2", name="Grok 2", provider="grok",
                  context_window=131072, max_output_tokens=4096,
                  input_price_per_mtok=2.00, output_price_per_mtok=10.00,
                  supports_tools=True),
    ]
