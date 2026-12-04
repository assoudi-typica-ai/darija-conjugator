"""The published dataset and the Space must come from the current code."""

import csv
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_paradigms_csv_is_up_to_date(tmp_path):
    out = tmp_path / "paradigms.csv"
    subprocess.run([sys.executable, str(ROOT / "scripts/export_paradigms.py"), str(out)], check=True)
    assert out.read_text(encoding="utf-8") == (ROOT / "data/paradigms.csv").read_text(encoding="utf-8"), (
        "data/paradigms.csv is stale: run python scripts/export_paradigms.py"
    )


def test_space_build_copies_package_unchanged(tmp_path):
    out = tmp_path / "space"
    subprocess.run([sys.executable, str(ROOT / "scripts/build_space.py"), str(out)], check=True)
    for f in ("__init__.py", "core.py", "cli.py", "data/verbs.csv"):
        assert (out / "darija_conj" / f).read_bytes() == (ROOT / "src/darija_conj" / f).read_bytes()
    assert (out / "index.html").exists() and (out / "manifest.json").exists()
