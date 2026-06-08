"""NVIDIA NIM provider — free inference credits on NVIDIA DGX Cloud."""

from __future__ import annotations

from mragent.providers.base import ModelInfo
from mragent.providers.openai_compat import OpenAICompatibleProvider


class NvidiaProvider(OpenAICompatibleProvider):
    """NVIDIA NIM provider via build.nvidia.com."""

    name = "nvidia"
    display_name = "NVIDIA NIM"
    requires_api_key = True
    base_url = "https://integrate.api.nvidia.com/v1"

    default_models = [
        ModelInfo(id="meta/llama-3.1-8b-instruct", name="Llama 3.1 8B Instruct", provider="nvidia",
                  context_window=128000, max_output_tokens=4096,
                  supports_tools=True),
        ModelInfo(id="meta/llama-3.1-70b-instruct", name="Llama 3.1 70B Instruct", provider="nvidia",
                  context_window=128000, max_output_tokens=4096,
                  supports_tools=True),
        ModelInfo(id="meta/llama-3.1-405b-instruct", name="Llama 3.1 405B Instruct", provider="nvidia",
                  context_window=128000, max_output_tokens=4096,
                  supports_tools=True),
        ModelInfo(id="mistralai/mistral-large-2-instruct", name="Mistral Large 2", provider="nvidia",
                  context_window=128000, max_output_tokens=4096,
                  supports_tools=True),
        ModelInfo(id="nvidia/nemotron-4-340b-instruct", name="Nemotron 4 340B", provider="nvidia",
                  context_window=4096, max_output_tokens=4096),
        ModelInfo(id="google/gemma-2-27b-it", name="Gemma 2 27B", provider="nvidia",
                  context_window=8192, max_output_tokens=4096),
        ModelInfo(id="qwen/qwen2.5-coder-32b-instruct", name="Qwen 2.5 Coder 32B", provider="nvidia",
                  context_window=32768, max_output_tokens=4096,
                  supports_tools=True),
    ]
