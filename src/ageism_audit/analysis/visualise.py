"""Render figures into runs/<timestamp>/figures/.

Three artifacts:

* passage_by_coder_heatmap.png  : rows passages, cols coders (1/0)
* agreement_per_model.png       : bar chart of human vs meta agreement (or AI only fallback)
* theme_matrix.png + .csv       : framework dims plus AI themes, with human column

If the human row is missing, the heatmap omits it and the theme matrix marks
the human column as TBD (rather than blank or zero).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from ageism_audit.analysis.agreement import AgreementResult


def _heatmap_matrix(
    df: pd.DataFrame,
    *,
    include_human: bool,
) -> tuple[np.ndarray, list[str], list[int]]:
    if df.empty:
        return np.zeros((0, 0), dtype=int), [], []
    types_kept = ["inductive_agent", "framework_agent", "meta"]
    if include_human:
        types_kept.append("human")
    sub = df[df["coder_type"].isin(types_kept)]
    if sub.empty:
        return np.zeros((0, 0), dtype=int), [], []
    pivot = (
        sub.assign(_flag=1)
        .pivot_table(
            index="passage_id",
            columns="coder_id",
            values="_flag",
            aggfunc="max",
            fill_value=0,
        )
        .sort_index()
    )
    coder_order = sorted(
        pivot.columns.tolist(),
        key=lambda c: (0 if c == "human" else (1 if ":meta" in c else 2), c),
    )
    pivot = pivot[coder_order]
    return pivot.to_numpy(dtype=int), coder_order, [int(p) for p in pivot.index.tolist()]


def _render_heatmap(
    matrix: np.ndarray,
    coder_ids: list[str],
    passage_ids: list[int],
    path: Path,
) -> None:
    if matrix.size == 0:
        fig, ax = plt.subplots(figsize=(6, 2))
        ax.text(0.5, 0.5, "no data", ha="center", va="center")
        ax.axis("off")
        fig.tight_layout()
        fig.savefig(path, dpi=150)
        plt.close(fig)
        return
    n_rows, n_cols = matrix.shape
    height = max(3.0, 0.18 * n_rows + 1.5)
    width = max(6.0, 0.35 * n_cols + 2.0)
    fig, ax = plt.subplots(figsize=(width, height))
    ax.imshow(matrix, aspect="auto", cmap="Greys", interpolation="nearest", vmin=0, vmax=1)
    ax.set_xticks(range(n_cols))
    ax.set_xticklabels(coder_ids, rotation=90, fontsize=7)
    ax.set_yticks(range(n_rows))
    ax.set_yticklabels([f"p{p}" for p in passage_ids], fontsize=6)
    ax.set_xlabel("coder")
    ax.set_ylabel("passage")
    ax.set_title("Passage by coder, flagged (black) vs not (white)")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def _render_agreement_bar(result: AgreementResult, path: Path) -> None:
    fig, ax = plt.subplots(figsize=(7, 4))
    if result.human_present and result.human_vs_meta_flag_kappa:
        models = list(result.human_vs_meta_flag_kappa.keys())
        flag_vals = [result.human_vs_meta_flag_kappa.get(m, float("nan")) for m in models]
        dim_vals = [result.human_vs_meta_dimension_kappa.get(m, float("nan")) for m in models]
        x = np.arange(len(models))
        width = 0.35
        ax.bar(x - width / 2, flag_vals, width, label="kappa, flag")
        ax.bar(x + width / 2, dim_vals, width, label="kappa, dimension")
        ax.set_xticks(x)
        ax.set_xticklabels([m.replace(":meta", "") for m in models], rotation=20)
        ax.set_ylabel("Cohen kappa")
        ax.set_title("Human vs each meta analyst")
        ax.set_ylim(-0.2, 1.0)
        ax.axhline(0.0, color="black", linewidth=0.5)
        ax.legend()
    elif result.pairwise_meta_kappa:
        pairs = list(result.pairwise_meta_kappa.keys())
        vals = [result.pairwise_meta_kappa[p] for p in pairs]
        x = np.arange(len(pairs))
        ax.bar(x, vals)
        ax.set_xticks(x)
        ax.set_xticklabels(
            [p.replace(":meta", "") for p in pairs], rotation=20, fontsize=8
        )
        ax.set_ylabel("Cohen kappa, flag")
        ax.set_title(
            "Pairwise meta agreement (AI only). Human codes pending."
        )
        ax.set_ylim(-0.2, 1.0)
        ax.axhline(0.0, color="black", linewidth=0.5)
    else:
        ax.text(0.5, 0.5, "no agreement metrics available", ha="center", va="center")
        ax.axis("off")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def _render_theme_matrix(matrix: pd.DataFrame, png_path: Path, csv_path: Path) -> None:
    matrix.to_csv(csv_path, index=False)
    if matrix.empty:
        fig, ax = plt.subplots(figsize=(6, 2))
        ax.text(0.5, 0.5, "no themes", ha="center", va="center")
        ax.axis("off")
        fig.tight_layout()
        fig.savefig(png_path, dpi=150)
        plt.close(fig)
        return
    n_rows = len(matrix)
    height = max(2.0, 0.4 * n_rows + 1.5)
    fig, ax = plt.subplots(figsize=(11, height))
    ax.axis("off")
    cell_text: list[list[Any]] = matrix.astype(str).values.tolist()
    table = ax.table(
        cellText=cell_text,
        colLabels=list(matrix.columns),
        loc="center",
        cellLoc="left",
    )
    table.auto_set_font_size(False)
    table.set_fontsize(8)
    table.scale(1.0, 1.2)
    fig.tight_layout()
    fig.savefig(png_path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def render_figures(
    *,
    df: pd.DataFrame,
    result: AgreementResult,
    out_dir: Path,
) -> dict[str, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    heatmap_path = out_dir / "passage_by_coder_heatmap.png"
    bar_path = out_dir / "agreement_per_model.png"
    matrix_png = out_dir / "theme_matrix.png"
    matrix_csv = out_dir / "theme_matrix.csv"

    matrix, coder_ids, passage_ids = _heatmap_matrix(df, include_human=result.human_present)
    _render_heatmap(matrix, coder_ids, passage_ids, heatmap_path)
    _render_agreement_bar(result, bar_path)
    _render_theme_matrix(result.theme_matrix, matrix_png, matrix_csv)

    return {
        "heatmap": heatmap_path,
        "agreement_bar": bar_path,
        "theme_matrix_png": matrix_png,
        "theme_matrix_csv": matrix_csv,
    }
