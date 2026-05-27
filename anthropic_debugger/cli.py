"""Main CLI entry point — all Typer commands live here."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from anthropic_debugger import __version__
from anthropic_debugger.client import validate_api_key
from anthropic_debugger.cost import estimate_cost, list_models
from anthropic_debugger.diagnostics import (
    run_test_request,
    pretty_print_response,
    pretty_print_raw_json,
)
from anthropic_debugger.errors import explain_error, ERROR_EXPLANATIONS
from anthropic_debugger.streaming import run_streaming_diagnostic
from anthropic_debugger.token_utils import count_tokens, estimate_tokens_simple

app = typer.Typer(
    name="anthropic-debugger",
    help="Anthropic API Debugging Toolkit — diagnose, validate, and profile API calls.",
    add_completion=False,
)
console = Console()


def _version_callback(value: bool) -> None:
    if value:
        console.print(f"anthropic-debugger [cyan]{__version__}[/cyan]")
        raise typer.Exit()


@app.callback()
def main(
    version: Optional[bool] = typer.Option(
        None, "--version", "-v", callback=_version_callback, is_eager=True,
        help="Show version and exit.",
    ),
) -> None:
    pass


# ---------------------------------------------------------------------------
# validate-key
# ---------------------------------------------------------------------------

@app.command("validate-key")
def validate_key() -> None:
    """Check whether ANTHROPIC_API_KEY is set and valid by making a live API call."""
    console.print("[bold]Validating API key...[/bold]")
    ok, info = validate_api_key()
    if ok:
        console.print(Panel(
            f"[green]Key is valid![/green]\nPreview: [cyan]{info}[/cyan]",
            title="[green]Key Validation — Passed[/green]",
            border_style="green",
        ))
    else:
        console.print(Panel(
            f"[red]{info}[/red]",
            title="[red]Key Validation — Failed[/red]",
            border_style="red",
        ))
        raise typer.Exit(code=1)


# ---------------------------------------------------------------------------
# test-request
# ---------------------------------------------------------------------------

@app.command("test-request")
def test_request(
    model: str = typer.Option("claude-opus-4-7", "--model", "-m", help="Model ID to use."),
    prompt: str = typer.Option(
        "Reply with exactly three words: API is working.",
        "--prompt", "-p",
        help="Prompt to send.",
    ),
    max_tokens: int = typer.Option(64, "--max-tokens", help="Maximum output tokens."),
    raw: bool = typer.Option(False, "--raw", help="Print raw JSON result instead of table."),
) -> None:
    """Send a test message to the API and display the result."""
    console.print(f"[bold]Sending test request to[/bold] [cyan]{model}[/cyan]...")
    result = run_test_request(model=model, prompt=prompt, max_tokens=max_tokens)
    if raw:
        pretty_print_raw_json(result)
    else:
        pretty_print_response(result)
    if not result["success"]:
        raise typer.Exit(code=1)


# ---------------------------------------------------------------------------
# explain-error
# ---------------------------------------------------------------------------

@app.command("explain-error")
def explain_error_cmd(
    error_type: Optional[str] = typer.Argument(
        None,
        help=(
            "Error type slug to explain, e.g. 'rate_limit_error'. "
            "Omit to list all known error types."
        ),
    ),
    json_file: Optional[Path] = typer.Option(
        None, "--from-file", "-f",
        help="Path to a JSON error response file to parse and explain.",
    ),
) -> None:
    """Explain what an Anthropic API error means and how to fix it."""
    if json_file:
        try:
            data = json.loads(json_file.read_text())
            slug = data.get("error", {}).get("type") or data.get("type")
            if not slug:
                console.print("[red]Could not find an error type field in the JSON.[/red]")
                raise typer.Exit(code=1)
            error_type = slug
            console.print(f"[dim]Detected error type:[/dim] [cyan]{slug}[/cyan]\n")
        except (json.JSONDecodeError, FileNotFoundError) as exc:
            console.print(f"[red]Failed to read file:[/red] {exc}")
            raise typer.Exit(code=1)

    if not error_type:
        _list_all_errors()
        return

    info = explain_error(error_type)
    if not info:
        console.print(f"[red]Unknown error type:[/red] '{error_type}'")
        console.print("[dim]Run without arguments to list all known types.[/dim]")
        raise typer.Exit(code=1)

    severity_color = {"critical": "red", "high": "yellow", "medium": "cyan"}.get(
        info["severity"], "white"
    )
    console.print(Panel(
        f"[bold]Cause:[/bold] {info['cause']}\n\n"
        f"[bold green]Fix:[/bold green]\n{info['fix']}\n\n"
        f"[bold]Severity:[/bold] [{severity_color}]{info['severity'].upper()}[/{severity_color}]",
        title=f"[bold]{info['title']}[/bold] — [dim]{error_type}[/dim]",
        border_style=severity_color,
    ))


def _list_all_errors() -> None:
    table = Table(title="Known Anthropic API Error Types", header_style="bold cyan")
    table.add_column("Error Type", style="yellow")
    table.add_column("Title")
    table.add_column("Severity", justify="center")

    severity_color = {"critical": "red", "high": "yellow", "medium": "cyan"}
    for slug, info in ERROR_EXPLANATIONS.items():
        col = severity_color.get(info["severity"], "white")
        table.add_row(
            slug,
            info["title"],
            f"[{col}]{info['severity'].upper()}[/{col}]",
        )

    console.print(table)
    console.print("\n[dim]Run: anthropic-debugger explain-error <error_type> for details.[/dim]")


# ---------------------------------------------------------------------------
# estimate-cost
# ---------------------------------------------------------------------------

@app.command("estimate-cost")
def estimate_cost_cmd(
    model: str = typer.Option("claude-opus-4-7", "--model", "-m", help="Model ID."),
    input_tokens: int = typer.Option(..., "--input", "-i", help="Number of input tokens."),
    output_tokens: int = typer.Option(..., "--output", "-o", help="Number of output tokens."),
    list_all: bool = typer.Option(False, "--list", "-l", help="List pricing for all models."),
) -> None:
    """Estimate the cost of an API call based on token counts."""
    if list_all:
        _print_pricing_table()
        return

    try:
        costs = estimate_cost(model, input_tokens, output_tokens)
    except KeyError as exc:
        console.print(f"[red]{exc}[/red]")
        raise typer.Exit(code=1)

    table = Table(title=f"Cost Estimate — {model}", header_style="bold green")
    table.add_column("Component", style="cyan")
    table.add_column("Tokens", justify="right")
    table.add_column("Cost (USD)", justify="right")

    table.add_row("Input", f"{input_tokens:,}", f"${costs['input_cost']:.6f}")
    table.add_row("Output", f"{output_tokens:,}", f"${costs['output_cost']:.6f}")
    table.add_row("[bold]Total[/bold]", f"{input_tokens + output_tokens:,}",
                  f"[bold]${costs['total_cost']:.6f}[/bold]")

    console.print(table)


def _print_pricing_table() -> None:
    models = list_models()
    table = Table(title="Model Pricing", header_style="bold cyan")
    table.add_column("Model", style="yellow")
    table.add_column("Input ($/1M tokens)", justify="right")
    table.add_column("Output ($/1M tokens)", justify="right")

    for m in models:
        table.add_row(
            m["name"],
            f"${m['input_per_million']:.2f}",
            f"${m['output_per_million']:.2f}",
        )
    console.print(table)


# ---------------------------------------------------------------------------
# count-tokens
# ---------------------------------------------------------------------------

@app.command("count-tokens")
def count_tokens_cmd(
    prompt: str = typer.Argument(..., help="Text to count tokens for."),
    model: str = typer.Option("claude-opus-4-7", "--model", "-m", help="Model to count against."),
    local: bool = typer.Option(
        False, "--local", help="Use local character-based estimate (no API call)."
    ),
) -> None:
    """Count tokens in a prompt using the Anthropic token-count API."""
    if local:
        count = estimate_tokens_simple(prompt)
        console.print(f"[dim]Local estimate:[/dim] [bold]{count}[/bold] tokens")
        console.print("[dim](~4 chars per token — rough approximation)[/dim]")
    else:
        console.print(f"[bold]Counting tokens via API[/bold] (model: [cyan]{model}[/cyan])...")
        try:
            count = count_tokens(prompt, model=model)
            console.print(Panel(
                f"[bold cyan]{count}[/bold cyan] tokens",
                title="Token Count",
                border_style="cyan",
            ))
        except Exception as exc:
            console.print(f"[red]Token count failed:[/red] {exc}")
            raise typer.Exit(code=1)


# ---------------------------------------------------------------------------
# streaming-diagnostic
# ---------------------------------------------------------------------------

@app.command("streaming-diagnostic")
def streaming_diagnostic(
    model: str = typer.Option("claude-opus-4-7", "--model", "-m", help="Model ID."),
    prompt: str = typer.Option(
        "Count from 1 to 10, one number per line.",
        "--prompt", "-p",
        help="Prompt to stream.",
    ),
    max_tokens: int = typer.Option(256, "--max-tokens", help="Maximum output tokens."),
) -> None:
    """Run a streaming request and report latency, throughput, and token metrics."""
    console.print(
        f"[bold]Starting streaming diagnostic[/bold] (model: [cyan]{model}[/cyan])...\n"
    )
    result = run_streaming_diagnostic(model=model, prompt=prompt, max_tokens=max_tokens)
    if not result["success"]:
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
