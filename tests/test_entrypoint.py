import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_python_m_aquastock_runs_offline():
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src")
    completed = subprocess.run(
        [
            sys.executable,
            "-m",
            "aquastock",
            "--gallons",
            "20",
            "--filter-gph",
            "100",
            "--stock",
            "neon tetra=6",
        ],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert completed.returncode == 0
    assert "AquaStock" in completed.stdout
    assert completed.stderr == ""


def test_python_m_aquastock_list_species():
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src")
    completed = subprocess.run(
        [sys.executable, "-m", "aquastock", "--list-species", "--format", "json"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert completed.returncode == 0
    assert '"name": "AquaStock"' in completed.stdout
