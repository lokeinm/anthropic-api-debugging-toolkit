"""Tests for token utilities (local estimator only — no API calls)."""

import pytest

from anthropic_debugger.token_utils import estimate_tokens_simple


def test_estimate_tokens_simple_empty():
    assert estimate_tokens_simple("") >= 1


def test_estimate_tokens_simple_short():
    result = estimate_tokens_simple("Hello, world!")
    assert result >= 1
    assert result < 10


def test_estimate_tokens_simple_long():
    long_text = "word " * 1000
    result = estimate_tokens_simple(long_text)
    assert result > 100


def test_estimate_tokens_simple_scales_with_length():
    short = estimate_tokens_simple("short")
    long = estimate_tokens_simple("much longer text that has many more characters in it")
    assert long > short


def test_estimate_tokens_simple_returns_int():
    result = estimate_tokens_simple("test prompt")
    assert isinstance(result, int)
