"""OpenRouter provider — multi-model gateway with free tier."""

from __future__ import annotations

from mragent.providers.base import ModelInfo
from mragent.providers.openai_compat import OpenAICompatibleProvider


class OpenRouterProvider(OpenAICompatibleProvider):
    """OpenRouter provider — access hundreds of models through one API."""

    name = "openrouter"
    display_name = "OpenRouter"
    requires_api_key = True
    base_url = "https://openrouter.ai/api/v1"

    default_models = [
        # Free models
        ModelInfo(id="meta-llama/llama-3.1-8b-instruct:free", name="Llama 3.1 8B (Free)",
                  provider="openrouter", context_window=128000, max_output_tokens=4096,
                  supports_tools=True),
        ModelInfo(id="google/gemma-2-9b-it:free", name="Gemma 2 9B (Free)",
                  provider="openrouter", context_window=8192, max_output_tokens=4096),
        ModelInfo(id="mistralai/mistral-7b-instruct:free", name="Mistral 7B (Free)",
                  provider="openrouter", context_window=32768, max_output_tokens=4096),
        ModelInfo(id="qwen/qwen-2.5-coder-32b-instruct:free", name="Qwen 2.5 Coder 32B (Free)",
                  provider="openrouter", context_window=32768, max_output_tokens=4096,
                  supports_tools=True),
        # Paid models
        ModelInfo(id="anthropic/claude-sonnet-4", name="Claude Sonnet 4",
                  provider="openrouter", context_window=200000, max_output_tokens=8192,
                  input_price_per_mtok=3.00, output_price_per_mtok=15.00,
                  supports_tools=True),
        ModelInfo(id="openai/gpt-4o", name="GPT-4o",
                  provider="openrouter", context_window=128000, max_output_tokens=16384,
                  input_price_per_mtok=2.50, output_price_per_mtok=10.00,
                  supports_tools=True, supports_vision=True),
        ModelInfo(id="google/gemini-2.5-pro", name="Gemini 2.5 Pro",
                  provider="openrouter", context_window=1000000, max_output_tokens=8192,
                  input_price_per_mtok=1.25, output_price_per_mtok=10.00,
                  supports_tools=True),
        ModelInfo(id="deepseek/deepseek-coder", name="DeepSeek Coder",
                  provider="openrouter", context_window=128000, max_output_tokens=4096,
                  input_price_per_mtok=0.14, output_price_per_mtok=0.28,
                  supports_tools=True),
    ]

    async def list_models(self) -> list[ModelInfo]:
        """List models from OpenRouter API with live pricing."""
        try:
            import httpx
            async with httpx.AsyncClient() as client:
                resp = await client.get(
                    "https://openrouter.ai/api/v1/models",
                    headers={"Authorization": f"Bearer {self._api_key}"},
                    timeout=10.0,
                )
                if resp.status_code == 200:
                    data = resp.json()
                    models = []
                    for m in data.get("data", []):
                        model_id = m.get("id", "")
                        pricing = m.get("pricing", {})
                        models.append(ModelInfo(
                            id=model_id,
                            name=m.get("name", model_id),
                            provider="openrouter",
                            context_window=m.get("context_length", 128000),
                            max_output_tokens=m.get("top_provider", {}).get(
                                "max_completion_tokens", 4096
                            ),
                            input_price_per_mtok=float(pricing.get("prompt", 0)) * 1_000_000,
                            output_price_per_mtok=float(pricing.get("completion", 0)) * 1_000_000,
                            supports_tools="tools" in m.get("supported_parameters", []),
                        ))
                    # Sort: free first, then by name
                    models.sort(key=lambda x: (not x.is_free, x.name))
                    return models[:50]  # Limit to top 50
        except Exception:
            pass
        return self.default_models
