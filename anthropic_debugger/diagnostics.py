"""Run test requests and pretty-print API responses."""

from __future__ import annotations

import json
import time
from typing import Any

import anthropic
from rich.console import Console
from rich.panel import Panel
from rich.syntax import Syntax
from rich.table import Table

from anthropic_debugger.client import build_client
from anthropic_debugger.errors import get_error_from_exception, explain_error

console = Console()

DEFAULT_MODEL = "claude-opus-4-7"
DEFAULT_PROMPT = "Reply with exactly three words: API is working."


def run_test_request(
    model: str = DEFAULT_MODEL,
    prompt: str = DEFAULT_PROMPT,
    max_tokens: int = 64,
) -> dict[str, Any]:
    """
    Send a test message to the API.

    Returns a dict with keys: success, model, prompt, response, latency_ms,
    input_tokens, output_tokens, and optionally error_type / error_detail.
    """
    client = build_client()
    start = time.monotonic()

    try:
        message = client.messages.create(
            model=model,
            max_tokens=max_tokens,
            messages=[{"role": "user", "content": prompt}],
        )
        latency_ms = int((time.monotonic() - start) * 1000)
        text = message.content[0].text if message.content else ""
        return {
            "success": True,
            "model": model,
            "prompt": prompt,
            "response": text,
            "latency_ms": latency_ms,
            "input_tokens": message.usage.input_tokens,
            "output_tokens": message.usage.output_tokens,
            "stop_reason": message.stop_reason,
            "request_id": getattr(message, "_request_id", None),
        }
    except Exception as exc:
        latency_ms = int((time.monotonic() - start) * 1000)
        error_type, error_detail = get_error_from_exception(exc)
        return {
            "success": False,
            "model": model,
            "prompt": prompt,
            "latency_ms": latency_ms,
            "error_type": error_type,
            "error_detail": error_detail,
        }


def pretty_print_response(result: dict[str, Any]) -> None:
    """Render a test-request result dict to the terminal using Rich."""
    if result["success"]:
        _print_success(result)
    else:
        _print_failure(result)


def _print_success(result: dict[str, Any]) -> None:
    table = Table(title="Test Request — Success", show_header=True, header_style="bold green")
    table.add_column("Field", style="cyan", no_wrap=True)
    table.add_column("Value")

    table.add_row("Model", result["model"])
    table.add_row("Prompt", result["prompt"])
    table.add_row("Response", result["response"])
    table.add_row("Latency", f"{result['latency_ms']} ms")
    table.add_row("Input tokens", str(result["input_tokens"]))
    table.add_row("Output tokens", str(result["output_tokens"]))
    table.add_row("Stop reason", result.get("stop_reason", "—"))
    if result.get("request_id"):
        table.add_row("Request ID", result["request_id"])

    console.print(table)


def _print_failure(result: dict[str, Any]) -> None:
    error_type = result.get("error_type", "unknown_error")
    error_detail = result.get("error_detail", {})
    explanation = explain_error(error_type)

    table = Table(title="Test Request — Failed", show_header=True, header_style="bold red")
    table.add_column("Field", style="cyan", no_wrap=True)
    table.add_column("Value")

    table.add_row("Model", result["model"])
    table.add_row("Error type", error_type)
    table.add_row("Message", error_detail.get("message", "—"))
    if error_detail.get("status_code"):
        table.add_row("Status code", str(error_detail["status_code"]))
    if error_detail.get("request_id"):
        table.add_row("Request ID", error_detail["request_id"])
    table.add_row("Latency", f"{result['latency_ms']} ms")

    console.print(table)

    if explanation:
        console.print(
            Panel(
                f"[bold]{explanation['cause']}[/bold]\n\n[green]Fix:[/green]\n{explanation['fix']}",
                title=f"[yellow]{explanation['title']}[/yellow]",
                border_style="yellow",
            )
        )


def pretty_print_raw_json(data: Any) -> None:
    """Pretty-print arbitrary JSON data with syntax highlighting."""
    json_str = json.dumps(data, indent=2, default=str)
    syntax = Syntax(json_str, "json", theme="monokai", line_numbers=False)
    console.print(syntax)
