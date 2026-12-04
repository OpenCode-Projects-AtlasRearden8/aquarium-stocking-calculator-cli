import json

from aquastock.calculator import analyze_stocking
from aquastock.data import DEFAULT_CATALOG
from aquastock.models import StockRequest
from aquastock.report import (
    build_payload,
    render_json,
    render_markdown,
    render_species_json,
    render_species_markdown,
    render_species_text,
    render_text,
)
from aquastock.schedule import build_schedule


def sample():
    requests = [
        StockRequest(DEFAULT_CATALOG.require("neon tetra"), 10),
        StockRequest(DEFAULT_CATALOG.require("bronze cory"), 6),
        StockRequest(DEFAULT_CATALOG.require("honey gourami"), 1),
    ]
    analysis = analyze_stocking(29, requests, filter_gph=150, temp_f=77)
    schedule = build_schedule(analysis, weeks=4)
    return analysis, schedule


def test_payload_has_expected_sections_and_is_json_safe():
    analysis, schedule = sample()
    payload = build_payload(analysis, schedule, explanation="Plain version.", explanation_error=None)
    assert payload["schema_version"] == 1
    assert payload["tool"]["name"] == "AquaStock"
    assert payload["tool"]["education_only"] is True
    assert payload["tank"]["gallons"] == 29
    assert len(payload["stocking"]) == 3
    assert payload["bioload"]["status_code"] == "comfortable"
    assert payload["status"]["code"] == "ok"
    assert payload["schedule"]["new_tank"] is False
    assert len(payload["schedule"]["weeks"]) == 4
    assert payload["explanation"] == "Plain version."
    assert "Education only" in payload["disclaimer"]
    json.dumps(payload)


def test_json_round_trip():
    analysis, schedule = sample()
    text = render_json(analysis, schedule, explanation="Plain version.")
    payload = json.loads(text)
    assert payload["stocking"][0]["key"] == "neon-tetra"
    assert payload["explanation"] == "Plain version."
    assert payload["explanation_error"] is None


def test_text_report_has_core_sections():
    analysis, schedule = sample()
    text = render_text(analysis, schedule)
    assert "AquaStock" in text
    assert "TANK" in text
    assert "STOCKING" in text
    assert "Neon Tetra" in text
    assert "WATER PARAMETERS" in text
    assert "FINDINGS" in text
    assert "WATER-CHANGE & TESTING PLAN" in text
    assert "Week 1" in text
    assert "Nitrate target" in text
    assert "Overall: Looks workable" in text


def test_text_report_includes_explanation_and_error_states():
    analysis, schedule = sample()
    text = render_text(analysis, schedule, explanation="This is the plain version.")
    assert "PLAIN-ENGLISH EXPLANATION" in text
    assert "This is the plain version." in text
    text = render_text(analysis, schedule, explanation_error="Ollama is offline.")
    assert "Not available: Ollama is offline." in text


def test_markdown_report_has_tables_and_sections():
    analysis, schedule = sample()
    markdown = render_markdown(analysis, schedule, explanation="Plain version.")
    assert markdown.startswith("# AquaStock freshwater stocking report")
    assert "## Tank" in markdown
    assert "## Stocking" in markdown
    assert "| Species | Count |" in markdown
    assert "## Findings" in markdown
    assert "## Water-change and testing plan" in markdown
    assert "## Method" in markdown
    assert "## Plain-English explanation" in markdown
    assert "Plain version." in markdown
    assert "Asdale Dynamics, LLC" in markdown


def test_markdown_escapes_pipes():
    analysis, schedule = sample()
    payload = render_markdown(analysis, schedule)
    assert "\\|" not in payload


def test_species_renders():
    text = render_species_text(DEFAULT_CATALOG)
    assert "Supported freshwater species" in text
    assert "Neon Tetra (neon-tetra)" in text
    markdown = render_species_markdown(DEFAULT_CATALOG)
    assert "| Neon Tetra | `neon-tetra` |" in markdown
    payload = json.loads(render_species_json(DEFAULT_CATALOG))
    assert len(payload["species"]) == len(DEFAULT_CATALOG.species)
    assert "key" in payload["species"][0]
    assert "waste_factor" in payload["species"][0]
    assert "prey_risk" in payload["species"][0]
