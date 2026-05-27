"""Error classification and explanation for Anthropic API errors."""

from __future__ import annotations

import json
from typing import Any

import anthropic


ERROR_EXPLANATIONS: dict[str, dict[str, str]] = {
    "authentication_error": {
        "title": "Authentication Error",
        "cause": "The API key is missing, malformed, or invalid.",
        "fix": (
            "1. Check that ANTHROPIC_API_KEY is set in your environment.\n"
            "2. Verify the key starts with 'sk-ant-'.\n"
            "3. Generate a new key at https://console.anthropic.com/settings/keys."
        ),
        "severity": "critical",
    },
    "permission_error": {
        "title": "Permission Error",
        "cause": "Your API key does not have access to the requested resource or feature.",
        "fix": (
            "1. Check that your account has access to the model you requested.\n"
            "2. Some models require allowlist access — contact Anthropic support.\n"
            "3. Ensure your organization billing is active."
        ),
        "severity": "critical",
    },
    "not_found_error": {
        "title": "Not Found Error",
        "cause": "The requested model ID or endpoint does not exist.",
        "fix": (
            "1. Double-check the model ID string (e.g. 'claude-opus-4-7').\n"
            "2. Use GET /v1/models to list available models.\n"
            "3. Ensure you are hitting the correct API endpoint."
        ),
        "severity": "high",
    },
    "invalid_request_error": {
        "title": "Invalid Request Error",
        "cause": "The request body contains invalid or missing parameters.",
        "fix": (
            "1. Review the error message for the specific field that failed validation.\n"
            "2. Ensure 'model', 'max_tokens', and 'messages' are all present.\n"
            "3. Check that 'messages' alternate between 'user' and 'assistant' roles.\n"
            "4. Verify 'max_tokens' is a positive integer within model limits."
        ),
        "severity": "high",
    },
    "rate_limit_error": {
        "title": "Rate Limit Error",
        "cause": "You have exceeded requests-per-minute, tokens-per-minute, or tokens-per-day limits.",
        "fix": (
            "1. Implement exponential backoff: wait 2^n seconds between retries.\n"
            "2. Cache responses where possible to reduce API calls.\n"
            "3. Review your usage tier and request a limit increase in the console.\n"
            "4. Spread traffic across multiple API keys if your use case permits."
        ),
        "severity": "medium",
    },
    "api_error": {
        "title": "API / Internal Server Error",
        "cause": "An unexpected error occurred on Anthropic's servers.",
        "fix": (
            "1. Retry the request with exponential backoff.\n"
            "2. Check the Anthropic status page for ongoing incidents.\n"
            "3. If the error persists, open a support ticket with the request ID."
        ),
        "severity": "medium",
    },
    "timeout_error": {
        "title": "Timeout Error",
        "cause": "The request took longer than the client timeout to receive a response.",
        "fix": (
            "1. Increase your client timeout setting.\n"
            "2. Use streaming to receive incremental output and avoid gateway timeouts.\n"
            "3. Reduce 'max_tokens' to limit response length.\n"
            "4. Consider breaking large prompts into smaller requests."
        ),
        "severity": "medium",
    },
    "overloaded_error": {
        "title": "Overloaded Error",
        "cause": "Anthropic's API is temporarily overloaded and cannot process new requests.",
        "fix": (
            "1. Retry with exponential backoff (start at ~30 seconds).\n"
            "2. Monitor the Anthropic status page for capacity updates.\n"
            "3. Queue requests and process them once the overload clears."
        ),
        "severity": "medium",
    },
}


def explain_error(error_type: str) -> dict[str, str] | None:
    """Return explanation dict for a known error type slug, or None if unknown."""
    return ERROR_EXPLANATIONS.get(error_type)


def get_error_from_exception(exc: Exception) -> tuple[str, dict[str, Any]]:
    """
    Map an anthropic SDK exception to (error_type_slug, detail_dict).

    Returns ("unknown_error", {...}) for unrecognised exceptions.
    """
    type_map: list[tuple[type, str]] = [
        (anthropic.AuthenticationError, "authentication_error"),
        (anthropic.PermissionDeniedError, "permission_error"),
        (anthropic.NotFoundError, "not_found_error"),
        (anthropic.BadRequestError, "invalid_request_error"),
        (anthropic.RateLimitError, "rate_limit_error"),
        (anthropic.APITimeoutError, "timeout_error"),
        (anthropic.InternalServerError, "api_error"),
    ]

    # 529 overloaded responses surface as InternalServerError with status 529;
    # we reclassify them here for a more specific explanation.
    if isinstance(exc, anthropic.InternalServerError) and getattr(exc, "status_code", 0) == 529:
        error_type = "overloaded_error"

    error_type = "unknown_error"
    for exc_class, slug in type_map:
        if isinstance(exc, exc_class):
            error_type = slug
            break

    detail: dict[str, Any] = {"message": str(exc)}

    if hasattr(exc, "status_code"):
        detail["status_code"] = exc.status_code  # type: ignore[attr-defined]
    if hasattr(exc, "request_id"):
        detail["request_id"] = exc.request_id  # type: ignore[attr-defined]
    if hasattr(exc, "body") and exc.body:  # type: ignore[attr-defined]
        try:
            body = exc.body  # type: ignore[attr-defined]
            detail["body"] = body if isinstance(body, dict) else json.loads(body)
        except Exception:
            pass

    return error_type, detail
