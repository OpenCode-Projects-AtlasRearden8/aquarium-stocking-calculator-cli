"""Optional plain-English explanation through an OpenAI-compatible endpoint."""

from __future__ import annotations

import json
import urllib.error
import urllib.request

from .models import Analysis, ExplainResult, Schedule

DEFAULT_BASE_URL = "http://localhost:11434/v1"
DEFAULT_MODEL = "llama3.2"
DEFAULT_TIMEOUT = 30.0


def build_prompt(analysis: Analysis, schedule: Schedule) -> str:
    """Create a grounded prompt that asks only for plain-language explanation."""
    stocking = "\n".join(
        f"- {line.count} x {line.species.name} "
        f"({line.species.adult_size_in:g} in adult, "
        f"{line.total_load:g} load units)"
        for line in analysis.lines
    )
    findings = (
        "\n".join(
            f"- {finding.severity.upper()}: {finding.message}"
            for finding in analysis.findings
        )
        or "- No load or compatibility issues were flagged."
    )
    temp = (
        f"{analysis.target_temp_f:g} F target, shared range "
        f"{analysis.temp_overlap[0]:g}-{analysis.temp_overlap[1]:g} F"
        if analysis.temp_overlap is not None and analysis.target_temp_f is not None
        else "no shared temperature range"
    )
    ph = (
        f"{analysis.target_ph:g} target, shared range "
        f"{analysis.ph_overlap[0]:g}-{analysis.ph_overlap[1]:g}"
        if analysis.ph_overlap is not None and analysis.target_ph is not None
        else "no shared pH range"
    )
    first_week = schedule.weeks[0]
    plan = (
        f"{first_week.percent}% water change"
        + (f" x {first_week.changes} per week" if first_week.changes > 1 else " weekly")
        + f"; tests: {', '.join(first_week.tests)}"
    )

    return f"""You are a patient freshwater aquarium educator for a first-year keeper.
Explain the checked report below in plain English. Use only these facts. Do not
invent a diagnosis, do not recommend medication, and do not give medical advice.
Be warm and direct, never condescending. Use 3 short paragraphs and at most 220
words. Name the single biggest risk, give one concrete next action, and say that
this is education only.

Tank: {analysis.gallons:g} gallons
Filter: {analysis.filter_gph:g} GPH ({analysis.turnover_per_hour:.2f}x turnover)
Capacity: {analysis.capacity_units:g} load units
Estimated load: {analysis.total_load:g} units ({analysis.load_percent:.1f}%, {analysis.load_status})
Temperature: {temp}
pH: {ph}
First maintenance step: {plan}

Stocking:
{stocking}

Findings:
{findings}
"""


def chat_endpoint(base_url: str) -> str:
    """Normalize an OpenAI-compatible base URL into a chat-completions URL."""
    base = base_url.strip().rstrip("/")
    if not base:
        raise ValueError("Endpoint URL cannot be empty.")
    if base.endswith("/chat/completions"):
        return base
    if base.endswith("/v1"):
        return base + "/chat/completions"
    return base + "/v1/chat/completions"


def request_explanation(
    prompt: str,
    base_url: str = DEFAULT_BASE_URL,
    model: str = DEFAULT_MODEL,
    timeout: float = DEFAULT_TIMEOUT,
    api_key: str | None = None,
) -> ExplainResult:
    """Ask a local or hosted OpenAI-compatible model for a plain explanation.

    Failures are returned instead of raised so the rest of the report still
    works when Ollama is not running.
    """
    try:
        endpoint = chat_endpoint(base_url)
    except ValueError as exc:
        return ExplainResult(ok=False, error=str(exc))

    body = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": "You explain aquarium planning results clearly and safely.",
            },
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.4,
        "max_tokens": 400,
        "stream": False,
    }
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    request = urllib.request.Request(
        endpoint,
        data=json.dumps(body).encode("utf-8"),
        headers=headers,
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read().decode("utf-8")
        payload = json.loads(raw)
        content = payload["choices"][0]["message"]["content"]
        if not isinstance(content, str) or not content.strip():
            raise ValueError("The endpoint returned an empty explanation.")
        return ExplainResult(ok=True, text=content.strip())
    except urllib.error.HTTPError as exc:
        return ExplainResult(
            ok=False,
            error=(
                f"The explanation endpoint returned HTTP {exc.code}. "
                "Check the base URL, model name, and whether the server is running."
            ),
        )
    except urllib.error.URLError as exc:
        return ExplainResult(
            ok=False,
            error=(
                f"Could not reach the explanation endpoint ({exc.reason}). "
                "Start Ollama or pass --llm-base. The report itself is unaffected."
            ),
        )
    except TimeoutError:
        return ExplainResult(
            ok=False,
            error="The explanation request timed out. The report itself is unaffected.",
        )
    except (json.JSONDecodeError, KeyError, IndexError, TypeError, ValueError) as exc:
        return ExplainResult(
            ok=False,
            error=f"The endpoint response could not be read ({exc}).",
        )
