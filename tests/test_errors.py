"""Tests for error classification and explanation."""

import httpx
import pytest
import anthropic

from anthropic_debugger.errors import (
    explain_error,
    get_error_from_exception,
    ERROR_EXPLANATIONS,
)

_REQUEST = httpx.Request("POST", "https://api.anthropic.com/v1/messages")


def _make_response(status_code: int) -> httpx.Response:
    return httpx.Response(status_code, request=_REQUEST)


def test_explain_error_returns_dict_for_known_types():
    for slug in ERROR_EXPLANATIONS:
        result = explain_error(slug)
        assert result is not None
        assert "title" in result
        assert "cause" in result
        assert "fix" in result
        assert "severity" in result


def test_explain_error_returns_none_for_unknown():
    assert explain_error("not_a_real_error") is None


def test_all_severities_are_valid():
    valid = {"critical", "high", "medium", "low"}
    for slug, info in ERROR_EXPLANATIONS.items():
        assert info["severity"] in valid, f"{slug} has unknown severity: {info['severity']}"


def test_get_error_from_exception_auth():
    exc = anthropic.AuthenticationError(
        message="invalid x-api-key",
        response=_make_response(401),
        body={"type": "authentication_error", "message": "invalid x-api-key"},
    )
    slug, detail = get_error_from_exception(exc)
    assert slug == "authentication_error"
    assert "message" in detail


def test_get_error_from_exception_rate_limit():
    exc = anthropic.RateLimitError(
        message="rate limit exceeded",
        response=_make_response(429),
        body={"type": "rate_limit_error", "message": "rate limit exceeded"},
    )
    slug, detail = get_error_from_exception(exc)
    assert slug == "rate_limit_error"


def test_get_error_from_exception_unknown():
    slug, detail = get_error_from_exception(ValueError("something random"))
    assert slug == "unknown_error"
    assert "something random" in detail["message"]
