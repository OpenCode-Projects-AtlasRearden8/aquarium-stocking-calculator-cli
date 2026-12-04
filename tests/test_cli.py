import json

import pytest

from aquastock import cli
from aquastock.models import ExplainResult


def run(capsys, argv):
    code = cli.main(argv)
    captured = capsys.readouterr()
    return code, captured.out, captured.err


def test_list_species_text(capsys):
    code, out, err = run(capsys, ["--list-species"])
    assert code == 0
    assert err == ""
    assert "Supported freshwater species" in out
    assert "Neon Tetra" in out


def test_list_species_json(capsys):
    code, out, err = run(capsys, ["--list-species", "--format", "json"])
    assert code == 0
    assert err == ""
    payload = json.loads(out)
    assert payload["tool"]["name"] == "AquaStock"


def test_successful_text_report(capsys):
    code, out, err = run(
        capsys,
        [
            "--gallons",
            "29",
            "--filter-gph",
            "150",
            "--temp",
            "77",
            "--stock",
            "neon tetra=10",
            "--stock",
            "bronze cory=6",
            "--stock",
            "honey gourami=1",
        ],
    )
    assert code == 0
    assert err == ""
    assert "AquaStock" in out
    assert "Neon Tetra" in out
    assert "WATER-CHANGE & TESTING PLAN" in out
    assert "Overall: Looks workable" in out


def test_json_stdout(capsys):
    code, out, err = run(
        capsys,
        [
            "--gallons",
            "20",
            "--filter-gph",
            "100",
            "--stock",
            "neon tetra=6",
            "--format",
            "json",
        ],
    )
    assert code == 0
    assert err == ""
    payload = json.loads(out)
    assert payload["tank"]["gallons"] == 20
    assert payload["stocking"][0]["count"] == 6


def test_output_file_and_extra_exports(capsys, tmp_path):
    markdown_path = tmp_path / "report.md"
    json_path = tmp_path / "report.json"
    output_path = tmp_path / "report.txt"
    code, out, err = run(
        capsys,
        [
            "--gallons",
            "20",
            "--filter-gph",
            "100",
            "--stock",
            "neon tetra=6",
            "--output",
            str(output_path),
            "--markdown",
            str(markdown_path),
            "--json",
            str(json_path),
        ],
    )
    assert code == 0
    assert err == ""
    assert out == ""
    assert output_path.read_text(encoding="utf-8").startswith("AquaStock")
    assert markdown_path.read_text(encoding="utf-8").startswith("# AquaStock")
    payload = json.loads(json_path.read_text(encoding="utf-8"))
    assert payload["stocking"][0]["key"] == "neon-tetra"


def test_markdown_stdout(capsys):
    code, out, err = run(
        capsys,
        [
            "--gallons",
            "20",
            "--filter-gph",
            "100",
            "--stock",
            "zebra danio=6",
            "--format",
            "markdown",
        ],
    )
    assert code == 0
    assert err == ""
    assert out.startswith("# AquaStock freshwater stocking report")
    assert "## Water-change and testing plan" in out


def test_new_tank_flag(capsys):
    code, out, err = run(
        capsys,
        [
            "--gallons",
            "20",
            "--filter-gph",
            "100",
            "--stock",
            "zebra danio=6",
            "--new-tank",
            "--weeks",
            "6",
        ],
    )
    assert code == 0
    assert err == ""
    assert "new / cycling tank" in out
    assert "Week 6" in out
    assert "daily" in out


def test_assumed_filter_note(capsys):
    code, out, err = run(
        capsys,
        ["--gallons", "20", "--stock", "neon tetra=6"],
    )
    assert code == 0
    assert err == ""
    assert "assumed" in out.lower()
    assert "filter_assumed" not in out


def test_missing_gallons_is_an_error(capsys):
    code, out, err = run(capsys, ["--stock", "neon tetra=6"])
    assert code == 2
    assert out == ""
    assert "--gallons is required" in err


def test_missing_stock_is_an_error(capsys):
    code, out, err = run(capsys, ["--gallons", "20"])
    assert code == 2
    assert out == ""
    assert "at least one --stock" in err


def test_invalid_species_is_an_error(capsys):
    code, out, err = run(
        capsys, ["--gallons", "20", "--stock", "neon tetr=2"]
    )
    assert code == 2
    assert out == ""
    assert "Unknown species" in err
    assert "Neon Tetra" in err


def test_invalid_filter_is_an_error(capsys):
    code, out, err = run(
        capsys,
        ["--gallons", "20", "--filter-gph", "0", "--stock", "neon tetra=6"],
    )
    assert code == 2
    assert "Filter capacity" in err


def test_invalid_weeks_is_an_error(capsys):
    code, out, err = run(
        capsys,
        [
            "--gallons",
            "20",
            "--filter-gph",
            "100",
            "--stock",
            "neon tetra=6",
            "--weeks",
            "0",
        ],
    )
    assert code == 2
    assert "Weeks must be between" in err


def test_list_species_markdown_file(capsys, tmp_path):
    path = tmp_path / "species.md"
    code, out, err = run(
        capsys,
        ["--list-species", "--format", "markdown", "--output", str(path)],
    )
    assert code == 0
    assert out == ""
    assert err == ""
    assert path.read_text(encoding="utf-8").startswith("# AquaStock supported species")


def test_bad_output_path_is_an_error(capsys, tmp_path):
    code, out, err = run(
        capsys,
        [
            "--gallons",
            "20",
            "--filter-gph",
            "100",
            "--stock",
            "neon tetra=6",
            "--output",
            str(tmp_path / "missing" / "report.txt"),
        ],
    )
    assert code == 2
    assert err.startswith("error: Could not write")


def test_explain_success(monkeypatch, capsys):
    seen = {}

    def fake_request(prompt, **kwargs):
        seen["prompt"] = prompt
        seen["kwargs"] = kwargs
        return ExplainResult(ok=True, text="Here is the plain version.")

    monkeypatch.setattr(cli, "request_explanation", fake_request)
    code, out, err = run(
        capsys,
        [
            "--gallons",
            "20",
            "--filter-gph",
            "100",
            "--stock",
            "neon tetra=6",
            "--explain",
        ],
    )
    assert code == 0
    assert err == ""
    assert "PLAIN-ENGLISH EXPLANATION" in out
    assert "Here is the plain version." in out
    assert "Neon Tetra" in seen["prompt"]
    assert seen["kwargs"]["base_url"] == "http://localhost:11434/v1"


def test_explain_failure_does_not_break_report(monkeypatch, capsys):
    def fake_request(prompt, **kwargs):
        return ExplainResult(ok=False, error="Ollama is offline.")

    monkeypatch.setattr(cli, "request_explanation", fake_request)
    code, out, err = run(
        capsys,
        [
            "--gallons",
            "20",
            "--filter-gph",
            "100",
            "--stock",
            "neon tetra=6",
            "--explain",
        ],
    )
    assert code == 0
    assert err == ""
    assert "Not available: Ollama is offline." in out
    assert "WATER-CHANGE & TESTING PLAN" in out


def test_explain_passes_custom_endpoint_and_model(monkeypatch, capsys):
    seen = {}

    def fake_request(prompt, **kwargs):
        seen.update(kwargs)
        return ExplainResult(ok=True, text="ok")

    monkeypatch.setattr(cli, "request_explanation", fake_request)
    code, _, _ = run(
        capsys,
        [
            "--gallons",
            "20",
            "--filter-gph",
            "100",
            "--stock",
            "neon tetra=6",
            "--explain",
            "--llm-base",
            "http://example.test/v1",
            "--llm-model",
            "small-model",
            "--llm-timeout",
            "7",
        ],
    )
    assert code == 0
    assert seen["base_url"] == "http://example.test/v1"
    assert seen["model"] == "small-model"
    assert seen["timeout"] == 7


def test_explain_uses_api_key_from_environment(monkeypatch, capsys):
    monkeypatch.setenv("AQUASTOCK_API_KEY", "env-token")
    seen = {}

    def fake_request(prompt, **kwargs):
        seen.update(kwargs)
        return ExplainResult(ok=True, text="ok")

    monkeypatch.setattr(cli, "request_explanation", fake_request)
    code, _, _ = run(
        capsys,
        [
            "--gallons",
            "20",
            "--filter-gph",
            "100",
            "--stock",
            "neon tetra=6",
            "--explain",
        ],
    )
    assert code == 0
    assert seen["api_key"] == "env-token"


def test_version_exits_zero():
    with pytest.raises(SystemExit) as error:
        cli.main(["--version"])
    assert error.value.code == 0
