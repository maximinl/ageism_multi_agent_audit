"""Run the meta analyst against all 30 agent outputs from one model."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ageism_audit.clients.base import LLMClient
from ageism_audit.io import parse_json_lenient, prompt_hash, write_json
from ageism_audit.pipeline.run_agents import REPAIR_INSTRUCTION
from ageism_audit.prompts import META_PROMPT


def _bundle_agent_outputs(agent_outputs: list[dict[str, Any]]) -> str:
    """Serialise the 30 agent outputs into one block of text for the meta prompt."""
    chunks: list[str] = []
    for entry in agent_outputs:
        agent_name = entry.get("agent_name", "")
        run_index = entry.get("run_index", -1)
        status = entry.get("status", "")
        body = entry.get("output", {})
        chunks.append(
            f"--- agent: {agent_name} run: {run_index} status: {status} ---\n"
            f"{json.dumps(body, ensure_ascii=False, indent=2)}"
        )
    return "\n\n".join(chunks)


async def run_meta(
    *,
    client: LLMClient,
    transcript_id: str,
    transcript_text: str,
    agent_outputs: list[dict[str, Any]],
    out_dir: Path,
) -> dict[str, Any]:
    """Run meta synthesis. Returns the parsed result (or a failure record)."""
    bundle = _bundle_agent_outputs(agent_outputs)
    user_message = (
        f"Transcript:\n\n{transcript_text}\n\n"
        f"Agent outputs (30 in total, this model only):\n\n{bundle}"
    )

    response = await client.acomplete(META_PROMPT, user_message)
    elapsed = response.elapsed_seconds
    raw_text = response.text

    parsed: dict[str, Any] | None = None
    status = "ok"
    failure_reason: str | None = None
    try:
        candidate = parse_json_lenient(raw_text)
        if not isinstance(candidate, dict):
            msg = f"top level JSON is {type(candidate).__name__}, expected object"
            raise json.JSONDecodeError(msg, raw_text, 0)
        parsed = candidate
    except (json.JSONDecodeError, ValueError):
        repair_user = f"{user_message}\n\n{REPAIR_INSTRUCTION}\n\nYour previous output:\n{raw_text}"
        try:
            repaired = await client.acomplete(META_PROMPT, repair_user)
            elapsed += repaired.elapsed_seconds
            raw_text = repaired.text
            candidate2 = parse_json_lenient(raw_text)
            if isinstance(candidate2, dict):
                parsed = candidate2
            else:
                status = "failed"
                failure_reason = "repair returned non object JSON"
        except Exception as exc:
            status = "failed"
            failure_reason = f"repair raised: {exc!r}"

    if parsed is None and status == "ok":
        status = "failed"
        failure_reason = "could not parse JSON after repair"

    meta_path = out_dir / "meta.json"
    meta_meta_path = out_dir / "meta.meta.json"
    if parsed is not None:
        write_json(meta_path, parsed)
    else:
        meta_path.write_text(raw_text or "", encoding="utf-8")

    p_hash = prompt_hash(META_PROMPT + "\n\n" + user_message)
    write_json(
        meta_meta_path,
        {
            "transcript_id": transcript_id,
            "model_name": client.name,
            "model_id": response.model_id,
            "agent_name": "meta",
            "elapsed_seconds": round(elapsed, 3),
            "prompt_sha256": p_hash,
            "status": status,
            "failure_reason": failure_reason,
        },
    )

    return {
        "transcript_id": transcript_id,
        "model_name": client.name,
        "model_id": response.model_id,
        "elapsed_seconds": round(elapsed, 3),
        "status": status,
        "failure_reason": failure_reason,
        "parsed": parsed,
        "raw_text": raw_text,
    }
