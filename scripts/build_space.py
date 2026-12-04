"""Assemble the Hugging Face Space from this repository.

The Space is a Static Space: web/index.html loads the darija_conj Python package
(copied unchanged from src/) and runs it in the browser with Pyodide.
The GitHub workflow .github/workflows/deploy-space.yml runs this script and
uploads the result on every push to main, so the Space always matches GitHub.

Usage: python scripts/build_space.py [output_dir]   (default: build/space)
"""

import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def build(out: Path) -> None:
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    shutil.copy(ROOT / "web/index.html", out / "index.html")
    shutil.copy(ROOT / "web/space_README.md", out / "README.md")
    pkg = ROOT / "src/darija_conj"
    files = []
    for f in sorted(pkg.rglob("*")):
        if f.is_file() and f.suffix in {".py", ".csv"} and "__pycache__" not in f.parts:
            rel = Path("darija_conj") / f.relative_to(pkg)
            (out / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(f, out / rel)
            files.append(rel.as_posix())
    (out / "manifest.json").write_text(json.dumps({"files": files}, indent=1), encoding="utf-8")
    print(f"built Space in {out} ({len(files)} package files)")


if __name__ == "__main__":
    build(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "build/space")
