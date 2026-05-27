"""Cost estimation from pricing config."""

from __future__ import annotations

from pathlib import Path

import yaml

_PRICING_PATH = Path(__file__).parent.parent / "config" / "pricing.yml"
_pricing_cache: dict | None = None


def load_pricing() -> dict:
    """Load and cache pricing data from config/pricing.yml."""
    global _pricing_cache
    if _pricing_cache is None:
        with open(_PRICING_PATH) as fh:
            _pricing_cache = yaml.safe_load(fh)
    return _pricing_cache


def estimate_cost(
    model: str,
    input_tokens: int,
    output_tokens: int,
) -> dict[str, float]:
    """
    Return a dict with input_cost, output_cost, and total_cost (all in USD).

    Raises KeyError if the model is not found in pricing.yml.
    """
    pricing = load_pricing()
    models: dict = pricing.get("models", {})

    if model not in models:
        known = ", ".join(models.keys())
        raise KeyError(f"Model '{model}' not found in pricing config. Known: {known}")

    rates = models[model]
    input_cost = (input_tokens / 1_000_000) * rates["input_per_million"]
    output_cost = (output_tokens / 1_000_000) * rates["output_per_million"]
    return {
        "input_cost": round(input_cost, 6),
        "output_cost": round(output_cost, 6),
        "total_cost": round(input_cost + output_cost, 6),
    }


def list_models() -> list[dict]:
    """Return a list of {name, input_per_million, output_per_million} dicts."""
    pricing = load_pricing()
    return [
        {
            "name": name,
            "input_per_million": rates["input_per_million"],
            "output_per_million": rates["output_per_million"],
        }
        for name, rates in pricing.get("models", {}).items()
    ]
