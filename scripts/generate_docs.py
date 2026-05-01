"""Regenerate ``docs/methods.md`` and ``docs/glossary.md`` from code.

Reads from the structured constants in
``src/ageism_audit/prompts/coding_scheme.py``, the agent specs in
``src/ageism_audit/prompts/inductive.py`` and ``framework.py``, and the
``RunConfig`` in ``src/ageism_audit/config.py``. Run via ``make docs``.

Usage:
    python scripts/generate_docs.py
    python scripts/generate_docs.py --check
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ageism_audit.docgen import render_glossary_md, render_methods_md  # noqa: E402

DOCS_DIR = ROOT / "docs"
METHODS_PATH = DOCS_DIR / "methods.md"
GLOSSARY_PATH = DOCS_DIR / "glossary.md"


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="regenerate docs from code")
    parser.add_argument(
        "--check",
        action="store_true",
        help="exit non zero if the on disk docs differ from the generator output",
    )
    args = parser.parse_args()

    methods = render_methods_md()
    glossary = render_glossary_md()

    if args.check:
        existing_methods = METHODS_PATH.read_text(encoding="utf-8") if METHODS_PATH.exists() else ""
        existing_glossary = (
            GLOSSARY_PATH.read_text(encoding="utf-8") if GLOSSARY_PATH.exists() else ""
        )
        drift: list[str] = []
        if existing_methods != methods:
            drift.append(str(METHODS_PATH))
        if existing_glossary != glossary:
            drift.append(str(GLOSSARY_PATH))
        if drift:
            print(
                "docs are out of date with code. Run `make docs` to regenerate:\n  "
                + "\n  ".join(drift)
            )
            return 1
        print("docs are up to date with code.")
        return 0

    _write(METHODS_PATH, methods)
    _write(GLOSSARY_PATH, glossary)
    print(f"wrote {METHODS_PATH}")
    print(f"wrote {GLOSSARY_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
