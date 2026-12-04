from pathlib import Path

import aquastock

ROOT = Path(__file__).resolve().parents[1]


def test_license_has_exact_required_copyright_line():
    lines = (ROOT / "LICENSE").read_text(encoding="utf-8").splitlines()
    assert "MIT License" in lines
    assert "Copyright (c) 2026 Asdale Dynamics, LLC" in lines


def test_readme_has_usage_commands_and_credit():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "## Usage" in readme
    assert "PYTHONPATH=src python3 -m aquastock" in readme
    assert "aquastock --gallons" in readme
    assert "Asdale Dynamics, LLC" in readme
    assert "Education only" in readme
    assert "Copyright (c) 2026 Asdale Dynamics, LLC" in readme


def test_idea_file_has_build_verdict():
    idea = (ROOT / "idea.md").read_text(encoding="utf-8")
    assert "VERDICT: BUILD" in idea


def test_pyproject_version_matches_package_version():
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert f'version = "{aquastock.__version__}"' in pyproject
    assert 'license = { text = "MIT" }' in pyproject


def test_no_github_workflow_directory():
    assert not (ROOT / ".github" / "workflows").exists()


def test_source_has_no_todo_or_fixme_markers():
    for path in (ROOT / "src" / "aquastock").glob("*.py"):
        text = path.read_text(encoding="utf-8")
        assert "TODO" not in text
        assert "FIXME" not in text
