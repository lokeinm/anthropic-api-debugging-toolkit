"""Tests for cost estimation."""

import pytest

from anthropic_debugger.cost import estimate_cost, load_pricing, list_models


def test_load_pricing_returns_dict():
    pricing = load_pricing()
    assert isinstance(pricing, dict)
    assert "models" in pricing


def test_list_models_non_empty():
    models = list_models()
    assert len(models) > 0
    for m in models:
        assert "name" in m
        assert "input_per_million" in m
        assert "output_per_million" in m


def test_estimate_cost_opus():
    costs = estimate_cost("claude-opus-4-7", input_tokens=1_000_000, output_tokens=1_000_000)
    assert costs["input_cost"] == pytest.approx(5.00, abs=0.001)
    assert costs["output_cost"] == pytest.approx(25.00, abs=0.001)
    assert costs["total_cost"] == pytest.approx(30.00, abs=0.001)


def test_estimate_cost_haiku():
    costs = estimate_cost("claude-haiku-4-5", input_tokens=500_000, output_tokens=100_000)
    assert costs["input_cost"] == pytest.approx(0.50, abs=0.0001)
    assert costs["output_cost"] == pytest.approx(0.50, abs=0.0001)
    assert costs["total_cost"] == pytest.approx(1.00, abs=0.0001)


def test_estimate_cost_small_values():
    costs = estimate_cost("claude-opus-4-7", input_tokens=100, output_tokens=50)
    assert costs["total_cost"] > 0
    assert costs["input_cost"] < costs["output_cost"]


def test_estimate_cost_unknown_model_raises():
    with pytest.raises(KeyError, match="not_a_real_model"):
        estimate_cost("not_a_real_model", 100, 100)
