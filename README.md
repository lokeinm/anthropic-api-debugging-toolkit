# Anthropic API Debugging Toolkit

A command-line toolkit for diagnosing common Anthropic API issues. Built for **API support engineers**, **developer advocates**, and **developers** who need to quickly triage authentication failures, rate limit errors, streaming problems, and cost overruns.

---

## Why This Tool Exists

When developers hit issues with the Anthropic API, the root cause usually falls into one of a handful of categories: bad key, wrong model ID, malformed request body, rate limits, or network timeouts. This toolkit surfaces each of those failure modes with actionable fix guidance — the same checks an API support engineer runs manually when triaging a ticket.

---

## Features

| Command | What it does |
|---|---|
| `validate-key` | Verifies the API key with a live call and previews the key |
| `test-request` | Sends a configurable test message; pretty-prints response + token usage |
| `explain-error` | Explains any Anthropic error type and shows step-by-step fixes |
| `estimate-cost` | Calculates USD cost from input/output token counts |
| `count-tokens` | Counts tokens in a prompt via the API (or a local estimate) |
| `streaming-diagnostic` | Streams a response and reports TTFT, throughput, and stop reason |

---

## Installation

```bash
# Clone the repo
git clone https://github.com/your-username/anthropic-api-debugging-toolkit.git
cd anthropic-api-debugging-toolkit

# Create a virtual environment
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# Install (editable so you can iterate)
pip install -e ".[dev]"
```

---

## Configuration

```bash
cp .env.example .env
# Edit .env and set your key:
# ANTHROPIC_API_KEY=sk-ant-...
```

The toolkit reads `ANTHROPIC_API_KEY` from the environment (or a `.env` file). **The key is never hardcoded.**

---

## Usage

### Validate your API key

```bash
anthropic-debugger validate-key
```

```
Validating API key...
╭─ Key Validation — Passed ─╮
│ Key is valid!              │
│ Preview: sk-ant-api0...key │
╰────────────────────────────╯
```

---

### Send a test request

```bash
anthropic-debugger test-request
```

```
Sending test request to claude-opus-4-7...
┌─ Test Request — Success ───────────────────────────────┐
│ Field          │ Value                                  │
│ Model          │ claude-opus-4-7                        │
│ Prompt         │ Reply with exactly three words: ...    │
│ Response       │ API is working.                        │
│ Latency        │ 843 ms                                 │
│ Input tokens   │ 18                                     │
│ Output tokens  │ 4                                      │
│ Stop reason    │ end_turn                               │
└────────────────────────────────────────────────────────┘
```

Use a custom model and prompt:

```bash
anthropic-debugger test-request --model claude-haiku-4-5 --prompt "Say hello." --max-tokens 32
```

---

### Explain an error

```bash
anthropic-debugger explain-error rate_limit_error
```

```
╭─ Rate Limit Error — rate_limit_error ─────────────────────────────╮
│ Cause: You have exceeded requests-per-minute, tokens-per-minute,  │
│ or tokens-per-day limits.                                          │
│                                                                    │
│ Fix:                                                               │
│ 1. Implement exponential backoff: wait 2^n seconds between retries │
│ 2. Cache responses where possible to reduce API calls.             │
│ 3. Review your usage tier and request a limit increase.            │
│ 4. Spread traffic across multiple API keys if permitted.           │
│                                                                    │
│ Severity: MEDIUM                                                   │
╰────────────────────────────────────────────────────────────────────╯
```

Parse a JSON error file directly:

```bash
anthropic-debugger explain-error --from-file examples/sample_auth_error.json
```

List all known error types:

```bash
anthropic-debugger explain-error
```

---

### Estimate cost

```bash
anthropic-debugger estimate-cost --model claude-opus-4-7 --input 10000 --output 2000
```

```
┌─ Cost Estimate — claude-opus-4-7 ──────────────────────┐
│ Component  │ Tokens     │ Cost (USD)                    │
│ Input      │ 10,000     │ $0.000050                     │
│ Output     │ 2,000      │ $0.000050                     │
│ Total      │ 12,000     │ $0.000100                     │
└────────────────────────────────────────────────────────┘
```

List all model prices:

```bash
anthropic-debugger estimate-cost --list
```

---

### Count tokens

```bash
anthropic-debugger count-tokens "Summarize this document for me in three bullet points."
```

```
Counting tokens via API (model: claude-opus-4-7)...
╭─ Token Count ──╮
│    12 tokens   │
╰────────────────╯
```

Quick local estimate (no API call):

```bash
anthropic-debugger count-tokens "Some text here" --local
```

---

### Streaming diagnostic

```bash
anthropic-debugger streaming-diagnostic
```

```
Starting streaming diagnostic (model: claude-opus-4-7)...

┌─ Streaming response ─┐
1
2
3
...
10

┌─ Streaming Diagnostic Summary ──────────────────────────┐
│ Metric               │ Value                             │
│ Model                │ claude-opus-4-7                   │
│ Time to first token  │ 412 ms                            │
│ Total latency        │ 1,204 ms                          │
│ Input tokens         │ 16                                │
│ Output tokens        │ 22                                │
│ Throughput           │ 18.3 tokens/sec                   │
│ Stop reason          │ end_turn                          │
└─────────────────────────────────────────────────────────┘
```

---

## Running Tests

```bash
pytest
```

Tests cover error classification, cost math, and token estimation — no live API calls required.

---

## Error Types Covered

| Error | HTTP | Cause |
|---|---|---|
| `authentication_error` | 401 | Invalid or missing API key |
| `permission_error` | 403 | Key lacks access to requested resource |
| `not_found_error` | 404 | Unknown model ID or endpoint |
| `invalid_request_error` | 400 | Malformed request body |
| `rate_limit_error` | 429 | RPM / TPM / TPD limits exceeded |
| `api_error` | 500 | Internal server error |
| `timeout_error` | — | Client timeout waiting for response |
| `overloaded_error` | 529 | Anthropic capacity overloaded |

---

## Project Structure

```
anthropic_debugger/
  cli.py           # Typer CLI commands
  client.py        # API key loading + validation
  diagnostics.py   # Test requests + pretty-print
  errors.py        # Error explanations + exception mapping
  token_utils.py   # Token counting helpers
  cost.py          # Cost estimation from pricing.yml
  streaming.py     # Streaming diagnostic
config/
  pricing.yml      # Per-model token pricing
examples/
  sample_auth_error.json
  sample_rate_limit_error.json
  sample_timeout_error.json
tests/
  test_errors.py
  test_cost.py
  test_token_utils.py
```

---

## License

MIT
