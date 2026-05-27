"""Streaming diagnostic: stream a response and report timing/event metadata."""

from __future__ import annotations

import time
from typing import Any

from rich.console import Console
from rich.live import Live
from rich.panel import Panel
from rich.table import Table

from anthropic_debugger.client import build_client
from anthropic_debugger.errors import get_error_from_exception, explain_error

console = Console()

DEFAULT_MODEL = "claude-opus-4-7"
DEFAULT_PROMPT = "Count from 1 to 10, one number per line."


def run_streaming_diagnostic(
    model: str = DEFAULT_MODEL,
    prompt: str = DEFAULT_PROMPT,
    max_tokens: int = 256,
) -> dict[str, Any]:
    """
    Stream a response and collect timing + event diagnostics.

    Prints the streamed text in real-time, then shows a summary table.
    """
    client = build_client()

    chunks: list[str] = []
    first_token_ms: int | None = None
    start = time.monotonic()

    try:
        console.print(Panel("[bold cyan]Streaming response[/bold cyan]", expand=False))

        with client.messages.stream(
            model=model,
            max_tokens=max_tokens,
            messages=[{"role": "user", "content": prompt}],
        ) as stream:
            for text in stream.text_stream:
                if first_token_ms is None:
                    first_token_ms = int((time.monotonic() - start) * 1000)
                chunks.append(text)
                console.print(text, end="", highlight=False)

        console.print()  # newline after streamed output

        final = stream.get_final_message()
        total_ms = int((time.monotonic() - start) * 1000)
        full_text = "".join(chunks)

        result: dict[str, Any] = {
            "success": True,
            "model": model,
            "prompt": prompt,
            "full_response": full_text,
            "first_token_ms": first_token_ms,
            "total_ms": total_ms,
            "input_tokens": final.usage.input_tokens,
            "output_tokens": final.usage.output_tokens,
            "stop_reason": final.stop_reason,
            "tokens_per_second": round(
                final.usage.output_tokens / (total_ms / 1000), 1
            ) if total_ms > 0 else 0,
        }

        _print_stream_summary(result)
        return result

    except Exception as exc:
        total_ms = int((time.monotonic() - start) * 1000)
        error_type, error_detail = get_error_from_exception(exc)
        explanation = explain_error(error_type)

        console.print(f"\n[red]Streaming failed after {total_ms} ms[/red]")
        console.print(f"[red]Error type:[/red] {error_type}")
        console.print(f"[red]Message:[/red] {error_detail.get('message', str(exc))}")

        if explanation:
            console.print(
                Panel(
                    explanation["fix"],
                    title=f"[yellow]{explanation['title']} — Fix[/yellow]",
                    border_style="yellow",
                )
            )

        return {
            "success": False,
            "model": model,
            "prompt": prompt,
            "total_ms": total_ms,
            "first_token_ms": first_token_ms,
            "error_type": error_type,
            "error_detail": error_detail,
        }


def _print_stream_summary(result: dict[str, Any]) -> None:
    table = Table(title="Streaming Diagnostic Summary", header_style="bold green")
    table.add_column("Metric", style="cyan", no_wrap=True)
    table.add_column("Value")

    table.add_row("Model", result["model"])
    table.add_row("Time to first token", f"{result['first_token_ms']} ms")
    table.add_row("Total latency", f"{result['total_ms']} ms")
    table.add_row("Input tokens", str(result["input_tokens"]))
    table.add_row("Output tokens", str(result["output_tokens"]))
    table.add_row("Throughput", f"{result['tokens_per_second']} tokens/sec")
    table.add_row("Stop reason", result.get("stop_reason", "—"))

    console.print(table)
