"""Flatten all agent outputs and the human file into one long form DataFrame.

Columns:
    transcript_id, coder_id, coder_type, model, agent_name, run_index, quote,
    dimension, level_2_form, level_3_mechanism, rationale.

coder_type is one of: human, inductive_agent, framework_agent, meta.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd

LONG_FORM_COLUMNS: tuple[str, ...] = (
    "transcript_id",
    "coder_id",
    "coder_type",
    "model",
    "agent_name",
    "run_index",
    "quote",
    "dimension",
    "level_2_form",
    "level_3_mechanism",
    "rationale",
)


def _empty_df() -> pd.DataFrame:
    return pd.DataFrame(columns=list(LONG_FORM_COLUMNS))


def _read_json_safe(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return None


def _human_rows(human_path: Path | None, transcript_id: str) -> list[dict[str, Any]]:
    if human_path is None or not human_path.exists():
        return []
    payload = _read_json_safe(human_path)
    if not isinstance(payload, dict):
        return []
    if payload.get("status", "").upper() == "TBD":
        return []
    codes = payload.get("codes") or []
    if not isinstance(codes, list) or not codes:
        return []
    rows: list[dict[str, Any]] = []
    for code in codes:
        if not isinstance(code, dict):
            continue
        rows.append(
            {
                "transcript_id": transcript_id,
                "coder_id": "human",
                "coder_type": "human",
                "model": "",
                "agent_name": "",
                "run_index": -1,
                "quote": str(code.get("quote", "")).strip(),
                "dimension": str(code.get("dimension", "")),
                "level_2_form": str(code.get("level_2_form", "")),
                "level_3_mechanism": str(code.get("level_3_mechanism", "")),
                "rationale": str(code.get("rationale", "")),
            }
        )
    return rows


def _inductive_rows(
    payload: dict[str, Any],
    *,
    transcript_id: str,
    model: str,
    agent_name: str,
    run_index: int,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    themes = payload.get("themes") or []
    coder_id = f"{model}:{agent_name}:{run_index}"
    for theme in themes:
        if not isinstance(theme, dict):
            continue
        passages = theme.get("passages") or []
        if not passages:
            continue
        for p in passages:
            if not isinstance(p, dict):
                continue
            rows.append(
                {
                    "transcript_id": transcript_id,
                    "coder_id": coder_id,
                    "coder_type": "inductive_agent",
                    "model": model,
                    "agent_name": agent_name,
                    "run_index": run_index,
                    "quote": str(p.get("quote", "")).strip(),
                    "dimension": "",
                    "level_2_form": "",
                    "level_3_mechanism": "",
                    "rationale": str(p.get("rationale", "")),
                }
            )
    return rows


def _framework_rows(
    payload: dict[str, Any],
    *,
    transcript_id: str,
    model: str,
    agent_name: str,
    run_index: int,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    dimension = str(payload.get("dimension", "")).strip()
    if not dimension:
        dimension = agent_name.split("_")[1] if "_" in agent_name else ""
    codes = payload.get("codes") or []
    coder_id = f"{model}:{agent_name}:{run_index}"
    for code in codes:
        if not isinstance(code, dict):
            continue
        rows.append(
            {
                "transcript_id": transcript_id,
                "coder_id": coder_id,
                "coder_type": "framework_agent",
                "model": model,
                "agent_name": agent_name,
                "run_index": run_index,
                "quote": str(code.get("quote", "")).strip(),
                "dimension": dimension,
                "level_2_form": str(code.get("level_2_form", "")),
                "level_3_mechanism": str(code.get("level_3_mechanism", "")),
                "rationale": str(code.get("rationale", "")),
            }
        )
    return rows


def _meta_rows(
    payload: dict[str, Any],
    *,
    transcript_id: str,
    model: str,
) -> list[dict[str, Any]]:
    """Treat each consensus theme example_quote as one meta level row."""
    rows: list[dict[str, Any]] = []
    coder_id = f"{model}:meta"
    consensus = payload.get("consensus_themes") or []
    for theme in consensus:
        if not isinstance(theme, dict):
            continue
        quote = str(theme.get("example_quote", "")).strip()
        if not quote:
            continue
        rows.append(
            {
                "transcript_id": transcript_id,
                "coder_id": coder_id,
                "coder_type": "meta",
                "model": model,
                "agent_name": "meta",
                "run_index": 0,
                "quote": quote,
                "dimension": "",
                "level_2_form": "",
                "level_3_mechanism": "",
                "rationale": str(theme.get("label", "")),
            }
        )
    contested = payload.get("contested_passages") or []
    for cp in contested:
        if not isinstance(cp, dict):
            continue
        quote = str(cp.get("quote", "")).strip()
        if not quote:
            continue
        rows.append(
            {
                "transcript_id": transcript_id,
                "coder_id": coder_id,
                "coder_type": "meta",
                "model": model,
                "agent_name": "meta",
                "run_index": 0,
                "quote": quote,
                "dimension": "",
                "level_2_form": "",
                "level_3_mechanism": "",
                "rationale": "contested: "
                + " | ".join(str(s) for s in (cp.get("competing_interpretations") or [])),
            }
        )
    return rows


def build_long_form(
    *,
    run_dir: Path,
    transcript_id: str,
    human_codes_path: Path | None = None,
) -> pd.DataFrame:
    """Walk runs/<timestamp>/<model>/* and the human file to build the DataFrame."""
    rows: list[dict[str, Any]] = []

    rows.extend(_human_rows(human_codes_path, transcript_id))

    for model_dir in sorted(p for p in run_dir.iterdir() if p.is_dir()):
        model = model_dir.name
        if model.startswith(".") or model in {"figures"}:
            continue
        for agent_dir in sorted(p for p in model_dir.iterdir() if p.is_dir()):
            agent_name = agent_dir.name
            for output_path in sorted(agent_dir.glob("*.json")):
                if output_path.name.endswith(".meta.json"):
                    continue
                run_index = int(output_path.stem)
                payload = _read_json_safe(output_path)
                if not isinstance(payload, dict):
                    continue
                if agent_name.startswith("inductive_"):
                    rows.extend(
                        _inductive_rows(
                            payload,
                            transcript_id=transcript_id,
                            model=model,
                            agent_name=agent_name,
                            run_index=run_index,
                        )
                    )
                elif agent_name.startswith("framework_"):
                    rows.extend(
                        _framework_rows(
                            payload,
                            transcript_id=transcript_id,
                            model=model,
                            agent_name=agent_name,
                            run_index=run_index,
                        )
                    )
        meta_path = model_dir / "meta.json"
        if meta_path.exists():
            payload = _read_json_safe(meta_path)
            if isinstance(payload, dict):
                rows.extend(_meta_rows(payload, transcript_id=transcript_id, model=model))

    if not rows:
        return _empty_df()
    df = pd.DataFrame(rows, columns=list(LONG_FORM_COLUMNS))
    df["quote"] = df["quote"].astype(str).str.strip()
    return df[df["quote"].str.len() > 0].reset_index(drop=True)
