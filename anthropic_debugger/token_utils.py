"""Token counting utilities using the Anthropic token-count endpoint."""

from __future__ import annotations

from anthropic_debugger.client import build_client


def count_tokens(prompt: str, model: str = "claude-opus-4-7") -> int:
    """Return the token count for *prompt* against *model* using the server-side counter."""
    client = build_client()
    response = client.messages.count_tokens(
        model=model,
        messages=[{"role": "user", "content": prompt}],
    )
    return response.input_tokens


def estimate_tokens_simple(text: str) -> int:
    """Rough local estimate: ~4 characters per token (no API call required)."""
    return max(1, len(text) // 4)
