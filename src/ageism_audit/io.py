"""Filesystem helpers: load transcripts, write JSON, manage run timestamp directories."""

from __future__ import annotations

import datetime as _dt
import hashlib
import json
import re
from pathlib import Path
from typing import Any


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


def new_run_dir(root: Path) -> Path:
    timestamp = _dt.datetime.now(tz=_dt.UTC).strftime("%Y%m%dT%H%M%SZ")
    out = root / timestamp
    out.mkdir(parents=True, exist_ok=True)
    return out


def latest_run_dir(root: Path) -> Path | None:
    if not root.exists():
        return None
    candidates = sorted(p for p in root.iterdir() if p.is_dir() and not p.name.startswith("."))
    return candidates[-1] if candidates else None


def prompt_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


_FENCE_RE = re.compile(
    r"^\s*```(?:json|JSON)?\s*\n?(.*?)\n?\s*```\s*$",
    re.DOTALL,
)


def strip_code_fences(text: str) -> str:
    """Strip leading/trailing markdown code fences if present, otherwise return text unchanged."""
    match = _FENCE_RE.match(text.strip())
    if match:
        return match.group(1).strip()
    return text.strip()


def parse_json_lenient(text: str) -> Any:
    """Parse model output as JSON, stripping fences and whitespace first.

    Raises json.JSONDecodeError if it still does not parse.
    """
    cleaned = strip_code_fences(text)
    if not cleaned:
        raise json.JSONDecodeError("empty response", cleaned, 0)
    return json.loads(cleaned)
