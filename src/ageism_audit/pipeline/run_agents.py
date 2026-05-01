"""Run a single agent against a transcript, with one defensive JSON repair retry.

A failed run does not silently disappear. It is recorded in the manifest with
its raw text and the failure reason so downstream stages can decide what to do.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ageism_audit.clients.base import LLMClient
from ageism_audit.io import parse_json_lenient, prompt_hash, write_json


@dataclass
class AgentRunResult:
    transcript_id: str
    model_name: str
    model_id: str
    agent_name: str
    run_index: int
    elapsed_seconds: float
    prompt_sha256: str
    parsed: dict[str, Any] | None
    raw_text: str
    status: str
    failure_reason: str | None
    output_path: Path
    meta_path: Path


REPAIR_INSTRUCTION: str = (
    "Your previous output was not valid JSON. Return only valid JSON matching "
    "the schema given in the system prompt. No prose, no fences, no commentary."
)


async def run_agent(
    *,
    client: LLMClient,
    transcript_id: str,
    transcript_text: str,
    agent_name: str,
    system_prompt: str,
    run_index: int,
    out_dir: Path,
) -> AgentRunResult:
    """Run one agent once. Persist parsed JSON or raw failure to disk."""
    user_message = f"Transcript:\n\n{transcript_text}"
    response = await client.acomplete(system_prompt, user_message)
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
            repaired = await client.acomplete(system_prompt, repair_user)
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

    base = out_dir / agent_name
    base.mkdir(parents=True, exist_ok=True)
    out_path = base / f"{run_index}.json"
    meta_path = base / f"{run_index}.meta.json"

    if parsed is not None:
        write_json(out_path, parsed)
    else:
        out_path.write_text(raw_text or "", encoding="utf-8")

    p_hash = prompt_hash(system_prompt + "\n\n" + user_message)
    meta_payload = {
        "transcript_id": transcript_id,
        "model_name": client.name,
        "model_id": response.model_id,
        "agent_name": agent_name,
        "run_index": run_index,
        "elapsed_seconds": round(elapsed, 3),
        "prompt_sha256": p_hash,
        "status": status,
        "failure_reason": failure_reason,
    }
    write_json(meta_path, meta_payload)

    return AgentRunResult(
        transcript_id=transcript_id,
        model_name=client.name,
        model_id=response.model_id,
        agent_name=agent_name,
        run_index=run_index,
        elapsed_seconds=round(elapsed, 3),
        prompt_sha256=p_hash,
        parsed=parsed,
        raw_text=raw_text,
        status=status,
        failure_reason=failure_reason,
        output_path=out_path,
        meta_path=meta_path,
    )
