import io
import json
import urllib.error
from unittest.mock import MagicMock, patch

from aquastock.calculator import analyze_stocking
from aquastock.data import DEFAULT_CATALOG
from aquastock.explain import (
    build_prompt,
    chat_endpoint,
    request_explanation,
)
from aquastock.models import StockRequest
from aquastock.schedule import build_schedule


def sample():
    requests = [
        StockRequest(DEFAULT_CATALOG.require("neon tetra"), 10),
        StockRequest(DEFAULT_CATALOG.require("bronze cory"), 6),
    ]
    analysis = analyze_stocking(29, requests, filter_gph=150, temp_f=77)
    schedule = build_schedule(analysis, weeks=4)
    return analysis, schedule


def test_chat_endpoint_normalizes_common_bases():
    assert chat_endpoint("http://localhost:11434") == (
        "http://localhost:11434/v1/chat/completions"
    )
    assert chat_endpoint("http://localhost:11434/v1") == (
        "http://localhost:11434/v1/chat/completions"
    )
    assert chat_endpoint("http://localhost:11434/v1/") == (
        "http://localhost:11434/v1/chat/completions"
    )
    assert chat_endpoint("http://host/v1/chat/completions") == (
        "http://host/v1/chat/completions"
    )


def test_build_prompt_includes_grounded_facts():
    analysis, schedule = sample()
    prompt = build_prompt(analysis, schedule)
    assert "29 gallons" in prompt
    assert "150 GPH" in prompt
    assert "Neon Tetra" in prompt
    assert "Bronze Corydoras" in prompt
    assert "77 F target" in prompt
    assert "First maintenance step" in prompt
    assert "education only" in prompt
    assert "Do not" in prompt


def test_request_explanation_success():
    response = MagicMock()
    response.read.return_value = json.dumps(
        {"choices": [{"message": {"content": "  A plain answer.  "}}]}
    ).encode("utf-8")
    response.__enter__.return_value = response
    response.__exit__.return_value = False

    with patch(
        "aquastock.explain.urllib.request.urlopen", return_value=response
    ) as mocked:
        result = request_explanation(
            "hello",
            base_url="http://localhost:11434/v1",
            model="test-model",
            timeout=3,
        )

    assert result.ok is True
    assert result.text == "A plain answer."
    assert result.error is None
    request = mocked.call_args.args[0]
    assert request.full_url == "http://localhost:11434/v1/chat/completions"
    body = json.loads(request.data)
    assert body["model"] == "test-model"
    assert body["stream"] is False


def test_request_explanation_http_error_is_graceful():
    error = urllib.error.HTTPError(
        "http://localhost:11434/v1/chat/completions",
        503,
        "unavailable",
        {},
        io.BytesIO(b"down"),
    )
    with patch("aquastock.explain.urllib.request.urlopen", side_effect=error):
        result = request_explanation("hello")
    assert result.ok is False
    assert "HTTP 503" in result.error


def test_request_explanation_unreachable_is_graceful():
    error = urllib.error.URLError("connection refused")
    with patch("aquastock.explain.urllib.request.urlopen", side_effect=error):
        result = request_explanation("hello")
    assert result.ok is False
    assert "Could not reach" in result.error
    assert "report itself is unaffected" in result.error


def test_request_explanation_timeout_is_graceful():
    with patch("aquastock.explain.urllib.request.urlopen", side_effect=TimeoutError):
        result = request_explanation("hello")
    assert result.ok is False
    assert "timed out" in result.error


def test_request_explanation_malformed_response_is_graceful():
    response = MagicMock()
    response.read.return_value = b"not json"
    response.__enter__.return_value = response
    response.__exit__.return_value = False
    with patch("aquastock.explain.urllib.request.urlopen", return_value=response):
        result = request_explanation("hello")
    assert result.ok is False
    assert "could not be read" in result.error


def test_request_explanation_empty_content_is_graceful():
    response = MagicMock()
    response.read.return_value = json.dumps(
        {"choices": [{"message": {"content": "   "}}]}
    ).encode("utf-8")
    response.__enter__.return_value = response
    response.__exit__.return_value = False
    with patch("aquastock.explain.urllib.request.urlopen", return_value=response):
        result = request_explanation("hello")
    assert result.ok is False
    assert "empty explanation" in result.error


def test_request_explanation_empty_base_url():
    result = request_explanation("hello", base_url="   ")
    assert result.ok is False
    assert "cannot be empty" in result.error


def test_request_explanation_sends_optional_api_key():
    response = MagicMock()
    response.read.return_value = json.dumps(
        {"choices": [{"message": {"content": "Answer."}}]}
    ).encode("utf-8")
    response.__enter__.return_value = response
    response.__exit__.return_value = False
    with patch(
        "aquastock.explain.urllib.request.urlopen", return_value=response
    ) as mocked:
        request_explanation("hello", api_key="test-token")
    request = mocked.call_args.args[0]
    assert request.headers["Authorization"] == "Bearer test-token"
