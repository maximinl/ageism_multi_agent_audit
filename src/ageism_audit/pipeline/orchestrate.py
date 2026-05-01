"""End to end orchestration of the agent runs and meta synthesis.

Per transcript:
* For each model: 10 agents x 3 repeats run in parallel, capped at concurrency 5.
* After all 30 agent runs land, the meta analyst is called for that model.
* All outputs are persisted to runs/<timestamp>/<model>/.
* A per run manifest collects status and failure reasons.
"""

from __future__ import annotations

import asyncio
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from rich.console import Console
from rich.progress import (
    BarColumn,
    Progress,
    SpinnerColumn,
    TaskID,
    TextColumn,
    TimeElapsedColumn,
)

from ageism_audit.clients import make_client
from ageism_audit.config import get_config
from ageism_audit.io import new_run_dir, read_text, write_json
from ageism_audit.pipeline.run_agents import AgentRunResult, run_agent
from ageism_audit.pipeline.run_meta import run_meta
from ageism_audit.prompts import FRAMEWORK_AGENTS, INDUCTIVE_AGENTS


@dataclass
class OrchestrationResult:
    transcript_id: str
    run_dir: Path
    manifest_path: Path
    success_count: int
    failure_count: int


def _all_agent_specs() -> list[tuple[str, str]]:
    """Return [(agent_name, system_prompt), ...] for all 10 agents."""
    out: list[tuple[str, str]] = []
    for ind in INDUCTIVE_AGENTS:
        out.append((ind.name, ind.system_prompt))
    for fw in FRAMEWORK_AGENTS:
        out.append((fw.name, fw.system_prompt))
    return out


async def _run_one_model(
    *,
    model_name: str,
    transcript_id: str,
    transcript_text: str,
    run_dir: Path,
    progress: Progress,
    overall_task: TaskID,
    console: Console,
) -> tuple[list[AgentRunResult], dict[str, Any]]:
    cfg = get_config()
    client = make_client(model_name)
    sem = asyncio.Semaphore(cfg.concurrency_cap)
    model_dir = run_dir / model_name
    model_dir.mkdir(parents=True, exist_ok=True)

    async def _bounded(agent_name: str, prompt: str, run_index: int) -> AgentRunResult:
        async with sem:
            try:
                result = await run_agent(
                    client=client,
                    transcript_id=transcript_id,
                    transcript_text=transcript_text,
                    agent_name=agent_name,
                    system_prompt=prompt,
                    run_index=run_index,
                    out_dir=model_dir,
                )
            except Exception as exc:
                console.log(f"[red]error in {model_name}/{agent_name}/{run_index}: {exc!r}[/red]")
                result = AgentRunResult(
                    transcript_id=transcript_id,
                    model_name=model_name,
                    model_id=client.model_id,
                    agent_name=agent_name,
                    run_index=run_index,
                    elapsed_seconds=0.0,
                    prompt_sha256="",
                    parsed=None,
                    raw_text="",
                    status="failed",
                    failure_reason=f"orchestrator caught: {exc!r}",
                    output_path=model_dir / agent_name / f"{run_index}.json",
                    meta_path=model_dir / agent_name / f"{run_index}.meta.json",
                )
            progress.advance(overall_task)
            return result

    coros = [
        _bounded(agent_name, prompt, run_index)
        for (agent_name, prompt) in _all_agent_specs()
        for run_index in range(cfg.repeats_per_agent)
    ]
    agent_results = await asyncio.gather(*coros)

    bundle: list[dict[str, Any]] = [
        {
            "agent_name": r.agent_name,
            "run_index": r.run_index,
            "status": r.status,
            "output": r.parsed if r.parsed is not None else {},
        }
        for r in agent_results
    ]

    console.log(f"[cyan]running meta synthesis for {model_name}[/cyan]")
    meta_record = await run_meta(
        client=client,
        transcript_id=transcript_id,
        transcript_text=transcript_text,
        agent_outputs=bundle,
        out_dir=model_dir,
    )
    progress.advance(overall_task)
    return agent_results, meta_record


async def _run_async(transcript_path: Path, output_dir: Path) -> OrchestrationResult:
    cfg = get_config()
    console = Console()
    transcript_text = read_text(transcript_path)
    transcript_id = transcript_path.stem
    run_dir = new_run_dir(output_dir)
    console.log(f"[green]run directory: {run_dir}[/green]")

    write_json(
        run_dir / "config.json",
        {
            "transcript_id": transcript_id,
            "transcript_path": str(transcript_path),
            "models": [m.name for m in cfg.models],
            "model_ids": {m.name: m.display_id for m in cfg.models},
            "temperature": cfg.temperature,
            "max_output_tokens": cfg.max_output_tokens,
            "repeats_per_agent": cfg.repeats_per_agent,
            "concurrency_cap": cfg.concurrency_cap,
        },
    )

    total_units = len(cfg.models) * (
        len(_all_agent_specs()) * cfg.repeats_per_agent + 1
    )

    all_agent_results: list[AgentRunResult] = []
    all_meta_records: list[dict[str, Any]] = []

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("{task.completed}/{task.total}"),
        TimeElapsedColumn(),
        console=console,
    ) as progress:
        overall = progress.add_task("running agents and metas", total=total_units)
        for model in cfg.models:
            console.log(f"[bold]model: {model.name} ({model.display_id})[/bold]")
            agent_results, meta_record = await _run_one_model(
                model_name=model.name,
                transcript_id=transcript_id,
                transcript_text=transcript_text,
                run_dir=run_dir,
                progress=progress,
                overall_task=overall,
                console=console,
            )
            all_agent_results.extend(agent_results)
            all_meta_records.append(meta_record)

    manifest = {
        "transcript_id": transcript_id,
        "agents": [
            {
                "model_name": r.model_name,
                "agent_name": r.agent_name,
                "run_index": r.run_index,
                "status": r.status,
                "failure_reason": r.failure_reason,
                "elapsed_seconds": r.elapsed_seconds,
                "output_path": str(r.output_path.relative_to(run_dir)),
            }
            for r in all_agent_results
        ],
        "metas": [
            {
                "model_name": rec["model_name"],
                "status": rec["status"],
                "failure_reason": rec["failure_reason"],
                "elapsed_seconds": rec["elapsed_seconds"],
            }
            for rec in all_meta_records
        ],
    }
    manifest_path = run_dir / "manifest.json"
    write_json(manifest_path, manifest)

    success_count = sum(1 for r in all_agent_results if r.status == "ok") + sum(
        1 for r in all_meta_records if r["status"] == "ok"
    )
    failure_count = sum(1 for r in all_agent_results if r.status != "ok") + sum(
        1 for r in all_meta_records if r["status"] != "ok"
    )
    console.log(f"[green]done: {success_count} ok, {failure_count} failed[/green]")

    return OrchestrationResult(
        transcript_id=transcript_id,
        run_dir=run_dir,
        manifest_path=manifest_path,
        success_count=success_count,
        failure_count=failure_count,
    )


def run(transcript_path: Path | str, output_dir: Path | str) -> OrchestrationResult:
    """Synchronous entry point. Use this from scripts and the smoke test."""
    return asyncio.run(_run_async(Path(transcript_path), Path(output_dir)))


def to_dict(result: OrchestrationResult) -> dict[str, Any]:
    """Convenience for serialising the orchestration result."""
    return {
        **asdict(result),
        "run_dir": str(result.run_dir),
        "manifest_path": str(result.manifest_path),
    }
