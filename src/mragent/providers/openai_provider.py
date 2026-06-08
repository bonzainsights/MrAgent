"""OpenAI provider."""

from __future__ import annotations

from mragent.providers.base import ModelInfo
from mragent.providers.openai_compat import OpenAICompatibleProvider


class OpenAIProvider(OpenAICompatibleProvider):
    """OpenAI provider — GPT-4o, o1, etc."""

    name = "openai"
    display_name = "OpenAI"
    requires_api_key = True
    base_url = "https://api.openai.com/v1"

    default_models = [
        ModelInfo(id="gpt-4o", name="GPT-4o", provider="openai",
                  context_window=128000, max_output_tokens=16384,
                  input_price_per_mtok=2.50, output_price_per_mtok=10.00,
                  supports_tools=True, supports_vision=True),
        ModelInfo(id="gpt-4o-mini", name="GPT-4o Mini", provider="openai",
                  context_window=128000, max_output_tokens=16384,
                  input_price_per_mtok=0.15, output_price_per_mtok=0.60,
                  supports_tools=True, supports_vision=True),
        ModelInfo(id="o1", name="o1", provider="openai",
                  context_window=200000, max_output_tokens=100000,
                  input_price_per_mtok=15.00, output_price_per_mtok=60.00,
                  supports_tools=True),
        ModelInfo(id="o1-mini", name="o1 Mini", provider="openai",
                  context_window=128000, max_output_tokens=65536,
                  input_price_per_mtok=3.00, output_price_per_mtok=12.00,
                  supports_tools=True),
        ModelInfo(id="gpt-4-turbo", name="GPT-4 Turbo", provider="openai",
                  context_window=128000, max_output_tokens=4096,
                  input_price_per_mtok=10.00, output_price_per_mtok=30.00,
                  supports_tools=True, supports_vision=True),
    ]
