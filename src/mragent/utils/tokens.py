"""Token counting and cost estimation utilities."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class TokenUsage:
    """Tracks token usage for a session."""

    input_tokens: int = 0
    output_tokens: int = 0
    total_cost: float = 0.0
    model: str = ""
    context_window: int = 128000

    @property
    def total_tokens(self) -> int:
        return self.input_tokens + self.output_tokens

    @property
    def context_usage_pct(self) -> float:
        if self.context_window <= 0:
            return 0.0
        return (self.input_tokens / self.context_window) * 100

    def add(self, input_tokens: int, output_tokens: int,
            input_price_per_mtok: float = 0.0,
            output_price_per_mtok: float = 0.0) -> None:
        """Record token usage and calculate cost."""
        self.input_tokens += input_tokens
        self.output_tokens += output_tokens
        self.total_cost += (
            (input_tokens / 1_000_000) * input_price_per_mtok
            + (output_tokens / 1_000_000) * output_price_per_mtok
        )

    def format_usage(self) -> str:
        """Format usage for display in status bar."""
        parts = [f"IN {self._fmt(self.input_tokens)}", f"OUT {self._fmt(self.output_tokens)}"]
        if self.total_cost > 0:
            parts.append(f"${self.total_cost:.4f}")
        if self.context_window > 0:
            parts.append(f"CTX {self.context_usage_pct:.0f}%")
        return " │ ".join(parts)

    @staticmethod
    def _fmt(n: int) -> str:
        """Format token count for display."""
        if n >= 1_000_000:
            return f"{n / 1_000_000:.1f}M"
        elif n >= 1_000:
            return f"{n / 1_000:.1f}K"
        return str(n)

    def reset(self) -> None:
        """Reset counters."""
        self.input_tokens = 0
        self.output_tokens = 0
        self.total_cost = 0.0


def count_tokens_approximate(text: str) -> int:
    """Approximate token count using the ~4 chars per token heuristic.

    For accurate counting, use tiktoken with specific model encoding.
    This serves as a fast fallback for models/providers without tiktoken support.
    """
    return max(1, len(text) // 4)


def count_tokens_tiktoken(text: str, model: str = "gpt-4o") -> int:
    """Count tokens using tiktoken for OpenAI-compatible models."""
    try:
        import tiktoken
        try:
            enc = tiktoken.encoding_for_model(model)
        except KeyError:
            enc = tiktoken.get_encoding("cl100k_base")
        return len(enc.encode(text))
    except ImportError:
        return count_tokens_approximate(text)


@dataclass
class ModelPricing:
    """Pricing info for a model."""

    input_price_per_mtok: float = 0.0
    output_price_per_mtok: float = 0.0

    @property
    def is_free(self) -> bool:
        return self.input_price_per_mtok == 0.0 and self.output_price_per_mtok == 0.0

    def estimate_cost(self, input_tokens: int, output_tokens: int) -> float:
        return (
            (input_tokens / 1_000_000) * self.input_price_per_mtok
            + (output_tokens / 1_000_000) * self.output_price_per_mtok
        )
