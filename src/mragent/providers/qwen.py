"""Qwen / DashScope provider — Alibaba Cloud models."""

from __future__ import annotations

from mragent.providers.base import ModelInfo
from mragent.providers.openai_compat import OpenAICompatibleProvider


class QwenProvider(OpenAICompatibleProvider):
    """Qwen provider via DashScope — OpenAI-compatible API."""

    name = "qwen"
    display_name = "Qwen / DashScope"
    requires_api_key = True
    base_url = "https://dashscope-intl.aliyuncs.com/compatible-mode/v1"

    default_models = [
        ModelInfo(id="qwen-plus", name="Qwen Plus", provider="qwen",
                  context_window=131072, max_output_tokens=8192,
                  input_price_per_mtok=0.80, output_price_per_mtok=2.00,
                  supports_tools=True),
        ModelInfo(id="qwen-turbo", name="Qwen Turbo", provider="qwen",
                  context_window=131072, max_output_tokens=8192,
                  input_price_per_mtok=0.30, output_price_per_mtok=0.60,
                  supports_tools=True),
        ModelInfo(id="qwen-max", name="Qwen Max", provider="qwen",
                  context_window=32768, max_output_tokens=8192,
                  input_price_per_mtok=2.40, output_price_per_mtok=9.60,
                  supports_tools=True),
        ModelInfo(id="qwen-coder-plus", name="Qwen Coder Plus", provider="qwen",
                  context_window=131072, max_output_tokens=8192,
                  input_price_per_mtok=1.00, output_price_per_mtok=3.00,
                  supports_tools=True),
        ModelInfo(id="qwen2.5-coder-32b-instruct", name="Qwen 2.5 Coder 32B", provider="qwen",
                  context_window=32768, max_output_tokens=4096,
                  supports_tools=True),
    ]
