"""Build and validate the Anthropic API client."""

from __future__ import annotations

import os

import anthropic
from dotenv import load_dotenv

load_dotenv()


def build_client() -> anthropic.Anthropic:
    """Return an authenticated Anthropic client using ANTHROPIC_API_KEY from the environment."""
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise EnvironmentError(
            "ANTHROPIC_API_KEY is not set. "
            "Export it in your shell or add it to a .env file."
        )
    return anthropic.Anthropic(api_key=api_key)


def validate_api_key() -> tuple[bool, str]:
    """
    Attempt a lightweight API call to verify the key is valid.

    Returns (True, key_preview) on success, (False, error_message) on failure.
    """
    api_key = os.environ.get("ANTHROPIC_API_KEY", "")
    if not api_key:
        return False, "ANTHROPIC_API_KEY environment variable is not set."

    if not api_key.startswith("sk-ant-"):
        return False, f"Key format looks wrong — expected prefix 'sk-ant-', got '{api_key[:10]}...'."

    try:
        client = build_client()
        # Cheapest possible real call: 1-token prompt, 1-token output
        client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=1,
            messages=[{"role": "user", "content": "Hi"}],
        )
        preview = api_key[:12] + "..." + api_key[-4:]
        return True, preview
    except anthropic.AuthenticationError as exc:
        return False, f"Authentication failed: {exc}"
    except Exception as exc:
        return False, f"Unexpected error during validation: {exc}"
