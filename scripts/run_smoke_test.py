"""End to end smoke test runner.

Usage:
    python scripts/run_smoke_test.py
    python scripts/run_smoke_test.py --analysis-only
    python scripts/run_smoke_test.py --yes

Steps:
1. Verify the transcript and all three API keys are present.
2. Print a token cost estimate and ask for confirmation (y/n).
3. Run the agent pipeline (90 agent runs + 3 metas).
4. Build long form DataFrame, match passages, compute agreement, render figures.
5. Print summary tables: AI vs AI agreement, AI vs Human agreement.
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ageism_audit.analysis import (  # noqa: E402
    assign_passage_ids,
    build_long_form,
    compute_agreement,
    render_figures,
)
from ageism_audit.config import all_keys_present, get_config  # noqa: E402
from ageism_audit.io import latest_run_dir, write_json  # noqa: E402
from ageism_audit.pipeline import run as run_pipeline  # noqa: E402
from ageism_audit.prompts import FRAMEWORK_AGENTS, INDUCTIVE_AGENTS  # noqa: E402

TRANSCRIPT_PATH = ROOT / "data" / "transcripts" / "smoke_test_hansard_2023_02_01.txt"
HUMAN_CODES_PATH = ROOT / "data" / "human_codes" / "smoke_test_hansard_2023_02_01.json"
RUNS_DIR = ROOT / "runs"


def _estimate_tokens(transcript_chars: int) -> dict[str, int]:
    """Rough token estimate (4 chars per token), inflated for prompt + output budget."""
    cfg = get_config()
    n_models = len(cfg.models)
    n_agents = len(INDUCTIVE_AGENTS) + len(FRAMEWORK_AGENTS)
    n_repeats = cfg.repeats_per_agent

    transcript_tokens = transcript_chars // 4
    avg_prompt_tokens = transcript_tokens + 1500
    avg_output_tokens = cfg.max_output_tokens // 2

    per_agent_call = avg_prompt_tokens + avg_output_tokens
    total_agent_calls = n_models * n_agents * n_repeats
    agent_tokens = per_agent_call * total_agent_calls

    meta_prompt_tokens = transcript_tokens + 30 * (avg_output_tokens // 2) + 1500
    meta_call_tokens = meta_prompt_tokens + cfg.max_output_tokens
    meta_total = meta_call_tokens * n_models

    return {
        "agent_calls": total_agent_calls,
        "meta_calls": n_models,
        "estimated_total_tokens": agent_tokens + meta_total,
        "transcript_tokens": transcript_tokens,
    }


def _confirm(estimate: dict[str, int], skip_prompt: bool, console: Console) -> bool:
    console.print(
        Panel.fit(
            f"transcript tokens (rough): {estimate['transcript_tokens']:,}\n"
            f"agent calls: {estimate['agent_calls']}\n"
            f"meta calls : {estimate['meta_calls']}\n"
            f"estimated total tokens (rough, incl. prompt + output budget): "
            f"{estimate['estimated_total_tokens']:,}\n\n"
            "Costs depend on which models the SDKs route to. Order of magnitude only.",
            title="cost guardrail",
        )
    )
    if skip_prompt:
        console.print("[yellow]skip prompt set: continuing without confirmation[/yellow]")
        return True
    answer = input("Proceed? (y/n): ").strip().lower()
    return answer in {"y", "yes"}


def _verify_inputs(console: Console) -> bool:
    if not TRANSCRIPT_PATH.exists() or TRANSCRIPT_PATH.stat().st_size == 0:
        console.print(
            f"[red]transcript not found or empty: {TRANSCRIPT_PATH}\n"
            f"Run `make fetch` and follow the printed instructions.[/red]"
        )
        return False
    ok, missing = all_keys_present()
    if not ok:
        console.print(
            f"[red]missing API key environment variables: {', '.join(missing)}\n"
            f"Copy .env.example to .env and fill in the keys.[/red]"
        )
        return False
    if not HUMAN_CODES_PATH.exists():
        console.print(
            f"[yellow]human codes file not found: {HUMAN_CODES_PATH}\n"
            f"Continuing. Human vs model agreement will be skipped.[/yellow]"
        )
    return True


def _print_summary(
    *,
    console: Console,
    run_dir: Path,
    agreement_dict: dict,
    figure_paths: dict[str, Path],
) -> None:
    ai_table = Table(title="AI vs AI agreement")
    ai_table.add_column("metric")
    ai_table.add_column("value")
    for k, v in agreement_dict.get("pairwise_meta_kappa", {}).items():
        ai_table.add_row(
            f"pairwise meta kappa: {k}",
            f"{v:.3f}" if isinstance(v, (int, float)) and not math.isnan(v) else "nan",
        )
    f_kappa = agreement_dict.get("fleiss_kappa_flag")
    n_coders = agreement_dict.get("fleiss_kappa_n_coders", 0)
    n_passages = agreement_dict.get("fleiss_kappa_n_passages", 0)
    if f_kappa is not None:
        ai_table.add_row(
            f"Fleiss kappa, flag (n_coders={n_coders}, n_passages={n_passages})",
            f"{f_kappa:.3f}",
        )
    else:
        ai_table.add_row("Fleiss kappa, flag", "n/a")
    console.print(ai_table)

    h_table = Table(title="AI vs Human agreement")
    h_table.add_column("metric")
    h_table.add_column("value")
    if not agreement_dict.get("human_present"):
        h_table.add_row("status", "pending human coding")
    else:
        for k, v in agreement_dict.get("human_vs_meta_flag_kappa", {}).items():
            h_table.add_row(
                f"Cohen kappa, flag, human vs {k}",
                f"{v:.3f}" if isinstance(v, (int, float)) and not math.isnan(v) else "nan",
            )
        for k, v in agreement_dict.get("human_vs_meta_dimension_kappa", {}).items():
            h_table.add_row(
                f"Cohen kappa, dimension, human vs {k}",
                f"{v:.3f}" if isinstance(v, (int, float)) and not math.isnan(v) else "nan",
            )
    console.print(h_table)

    console.print(Panel.fit(f"run directory: {run_dir}", title="outputs"))
    fp = "\n".join(f"  {k}: {v}" for k, v in figure_paths.items())
    console.print(Panel.fit(fp, title="figures"))


def _run_analysis(
    console: Console,
    run_dir: Path,
    transcript_id: str,
) -> None:
    console.log(f"[cyan]building long form DataFrame from {run_dir}[/cyan]")
    df = build_long_form(
        run_dir=run_dir,
        transcript_id=transcript_id,
        human_codes_path=HUMAN_CODES_PATH,
    )
    df_with_ids, passages = assign_passage_ids(df)
    df_with_ids.to_csv(run_dir / "long_form.csv", index=False)
    passages.to_csv(run_dir / "passages.csv", index=False)

    result = compute_agreement(df_with_ids, passages)
    figures_dir = run_dir / "figures"
    figure_paths = render_figures(df=df_with_ids, result=result, out_dir=figures_dir)
    if not result.human_present:
        for note in result.notes:
            console.print(f"[yellow]{note}[/yellow]")

    convergence_path = run_dir / "convergence_map.csv"
    result.convergence_map.to_csv(convergence_path, index=False)
    write_json(run_dir / "agreement.json", result.to_dict())
    summary_payload = {
        "transcript_id": transcript_id,
        "human_present": result.human_present,
        "n_long_form_rows": len(df_with_ids),
        "n_passages": len(passages),
        "figures": {k: str(v) for k, v in figure_paths.items()},
        "agreement": result.to_dict(),
    }
    write_json(run_dir / "summary.json", summary_payload)

    _print_summary(
        console=console,
        run_dir=run_dir,
        agreement_dict=result.to_dict(),
        figure_paths=figure_paths,
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="ageism multi agent audit smoke test")
    parser.add_argument(
        "--analysis-only",
        action="store_true",
        help="reuse the latest runs/<timestamp>/ outputs and recompute analysis only",
    )
    parser.add_argument(
        "--yes",
        action="store_true",
        help="skip the interactive confirmation prompt",
    )
    args = parser.parse_args()

    console = Console()
    transcript_id = TRANSCRIPT_PATH.stem

    if args.analysis_only:
        run_dir = latest_run_dir(RUNS_DIR)
        if run_dir is None:
            console.print(
                "[red]no runs/ outputs found. Run the full smoke test first.[/red]"
            )
            return 1
        console.print(f"[cyan]analysis only mode: reusing {run_dir}[/cyan]")
        _run_analysis(console, run_dir, transcript_id)
        return 0

    if not _verify_inputs(console):
        return 1

    transcript_chars = TRANSCRIPT_PATH.stat().st_size
    estimate = _estimate_tokens(transcript_chars)
    if not _confirm(estimate, skip_prompt=args.yes, console=console):
        console.print("[yellow]aborted by user[/yellow]")
        return 0

    result = run_pipeline(TRANSCRIPT_PATH, RUNS_DIR)
    console.print(
        f"[green]pipeline finished. ok: {result.success_count}, "
        f"failed: {result.failure_count}[/green]"
    )
    write_json(
        result.run_dir / "pipeline_result.json",
        {
            "transcript_id": result.transcript_id,
            "run_dir": str(result.run_dir),
            "manifest_path": str(result.manifest_path),
            "success_count": result.success_count,
            "failure_count": result.failure_count,
        },
    )

    _run_analysis(console, result.run_dir, transcript_id)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
