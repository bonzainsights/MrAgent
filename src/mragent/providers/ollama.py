"""Ollama provider — local models, no API key needed."""

from __future__ import annotations

from mragent.providers.base import ModelInfo
from mragent.providers.openai_compat import OpenAICompatibleProvider


class OllamaProvider(OpenAICompatibleProvider):
    """Ollama provider for running models locally."""

    name = "ollama"
    display_name = "Ollama (Local)"
    requires_api_key = False
    base_url = "http://localhost:11434/v1"

    default_models = [
        ModelInfo(id="llama3.1:8b", name="Llama 3.1 8B", provider="ollama",
                  context_window=128000, max_output_tokens=4096),
        ModelInfo(id="llama3.1:70b", name="Llama 3.1 70B", provider="ollama",
                  context_window=128000, max_output_tokens=4096),
        ModelInfo(id="qwen2.5-coder:7b", name="Qwen 2.5 Coder 7B", provider="ollama",
                  context_window=32768, max_output_tokens=4096),
        ModelInfo(id="deepseek-coder-v2:latest", name="DeepSeek Coder V2", provider="ollama",
                  context_window=128000, max_output_tokens=4096),
        ModelInfo(id="mistral:7b", name="Mistral 7B", provider="ollama",
                  context_window=32768, max_output_tokens=4096),
        ModelInfo(id="codellama:13b", name="Code Llama 13B", provider="ollama",
                  context_window=16384, max_output_tokens=4096),
        ModelInfo(id="gemma2:9b", name="Gemma 2 9B", provider="ollama",
                  context_window=8192, max_output_tokens=4096),
    ]

    async def list_models(self) -> list[ModelInfo]:
        """List models from Ollama. Tries API first to get actual pulled models."""
        try:
            import httpx
            async with httpx.AsyncClient() as client:
                resp = await client.get("http://localhost:11434/api/tags", timeout=5.0)
                if resp.status_code == 200:
                    data = resp.json()
                    models = []
                    for m in data.get("models", []):
                        model_name = m.get("name", "")
                        # Try to match with known defaults for metadata
                        known = next(
                            (d for d in self.default_models if d.id == model_name or
                             model_name.startswith(d.id.split(":")[0])),
                            None,
                        )
                        if known:
                            models.append(ModelInfo(
                                id=model_name,
                                name=known.name,
                                provider="ollama",
                                context_window=known.context_window,
                                max_output_tokens=known.max_output_tokens,
                            ))
                        else:
                            models.append(ModelInfo(
                                id=model_name,
                                name=model_name,
                                provider="ollama",
                            ))
                    return models if models else self.default_models
        except Exception:
            pass
        return self.default_models

    async def is_available(self) -> bool:
        """Check if Ollama is running locally."""
        try:
            import httpx
            async with httpx.AsyncClient() as client:
                resp = await client.get("http://localhost:11434/api/version", timeout=2.0)
                return resp.status_code == 200
        except Exception:
            return False
