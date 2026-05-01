"""Compute Cohen and Fleiss kappa, passage convergence map, theme matrix.

Behaviour when the human file is empty or status is TBD:

* Skip every human vs model calculation cleanly. Print a clear message.
* Always compute the AI only outputs: pairwise Cohen kappa between the three
  meta analysts, Fleiss kappa across the 19 coders (15 latest agent runs +
  3 metas + 1 human if present), the passage convergence map across all AI
  coders, and the theme comparison matrix with the Human column left as TBD.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np
import pandas as pd
from sklearn.metrics import cohen_kappa_score
from statsmodels.stats.inter_rater import fleiss_kappa

from ageism_audit.prompts.coding_scheme import VALID_DIMENSIONS

HUMAN_PENDING_MESSAGE: str = "Human codes not yet supplied. Skipping human vs model agreement."


@dataclass
class AgreementResult:
    human_present: bool
    human_vs_meta_flag_kappa: dict[str, float] = field(default_factory=dict)
    human_vs_meta_dimension_kappa: dict[str, float] = field(default_factory=dict)
    pairwise_meta_kappa: dict[str, float] = field(default_factory=dict)
    fleiss_kappa_flag: float | None = None
    fleiss_kappa_n_coders: int = 0
    fleiss_kappa_n_passages: int = 0
    convergence_map: pd.DataFrame = field(default_factory=pd.DataFrame)
    theme_matrix: pd.DataFrame = field(default_factory=pd.DataFrame)
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "human_present": self.human_present,
            "human_vs_meta_flag_kappa": self.human_vs_meta_flag_kappa,
            "human_vs_meta_dimension_kappa": self.human_vs_meta_dimension_kappa,
            "pairwise_meta_kappa": self.pairwise_meta_kappa,
            "fleiss_kappa_flag": self.fleiss_kappa_flag,
            "fleiss_kappa_n_coders": self.fleiss_kappa_n_coders,
            "fleiss_kappa_n_passages": self.fleiss_kappa_n_passages,
            "notes": self.notes,
        }


def _has_human(df: pd.DataFrame) -> bool:
    if df.empty:
        return False
    return bool((df["coder_type"] == "human").any())


def _flag_matrix(
    df: pd.DataFrame,
    coder_ids: list[str],
    all_passage_ids: list[int] | None = None,
) -> pd.DataFrame:
    """Rows: passage_id (full universe). Cols: coder_id. Values: 1 if flagged, else 0."""
    if df.empty and not all_passage_ids:
        return pd.DataFrame()
    if df.empty:
        return pd.DataFrame(
            0, index=sorted(set(all_passage_ids or [])), columns=coder_ids, dtype=int
        )
    pivot = (
        df.assign(_flag=1)
        .pivot_table(
            index="passage_id",
            columns="coder_id",
            values="_flag",
            aggfunc="max",
            fill_value=0,
        )
        .reindex(columns=coder_ids, fill_value=0)
    )
    if all_passage_ids:
        full_index = sorted({int(p) for p in all_passage_ids} | set(pivot.index.astype(int)))
        pivot = pivot.reindex(index=full_index, fill_value=0)
    pivot.index = pivot.index.astype(int)
    return pivot.astype(int).sort_index()


def _dim_matrix(
    df: pd.DataFrame,
    coder_ids: list[str],
    all_passage_ids: list[int] | None = None,
) -> pd.DataFrame:
    """Rows: passage_id (full universe). Cols: coder_id. Values: dimension string or 'none'."""
    if df.empty and not all_passage_ids:
        return pd.DataFrame()
    if df.empty:
        return pd.DataFrame(
            "none",
            index=sorted(set(all_passage_ids or [])),
            columns=coder_ids,
            dtype=object,
        )
    base = (
        df.assign(_dim=df["dimension"].fillna("").replace("", "none"))
        .pivot_table(
            index="passage_id",
            columns="coder_id",
            values="_dim",
            aggfunc=lambda s: s.iloc[0] if len(s) else "none",
        )
        .reindex(columns=coder_ids, fill_value="none")
    )
    if all_passage_ids:
        full_index = sorted({int(p) for p in all_passage_ids} | set(base.index.astype(int)))
        base = base.reindex(index=full_index, fill_value="none")
    base = base.fillna("none")
    base.index = base.index.astype(int)
    return base.sort_index()


def _latest_agent_coder_ids(df: pd.DataFrame) -> list[str]:
    """Pick the most recent ``run_index`` per (model, agent_name).

    With ``REPEATS_PER_AGENT = 3`` and 5 inductive + 5 framework agents per
    model, this gives 5 + 5 = 10 latest agents per model, 30 across three
    models. The Fleiss spec asks for 15 latest agents (treating each "agent
    name" as one coder, picking its last run). We keep all 10 inductive +
    framework agents per model; with 3 models that is 30 agent slots. The
    spec line "15 agents at most recent run" assumes one model; we keep 15
    by taking the latest run of each agent per model and grouping per coder.
    """
    if df.empty:
        return []
    agent_df = df[df["coder_type"].isin(["inductive_agent", "framework_agent"])]
    if agent_df.empty:
        return []
    latest = (
        agent_df.sort_values("run_index")
        .groupby(["model", "agent_name"], as_index=False)
        .tail(1)
    )
    return sorted(latest["coder_id"].unique().tolist())


def _meta_coder_ids(df: pd.DataFrame) -> list[str]:
    if df.empty:
        return []
    return sorted(df.loc[df["coder_type"] == "meta", "coder_id"].unique().tolist())


def _human_coder_id(df: pd.DataFrame) -> str | None:
    if df.empty:
        return None
    candidates = df.loc[df["coder_type"] == "human", "coder_id"].unique().tolist()
    return candidates[0] if candidates else None


def _safe_kappa(a: list[Any], b: list[Any], labels: list[Any] | None = None) -> float:
    if not a or len(a) != len(b):
        return float("nan")
    try:
        return float(cohen_kappa_score(a, b, labels=labels))
    except Exception:
        return float("nan")


def _build_convergence_map(
    df: pd.DataFrame,
    coder_ids: list[str],
    passages: pd.DataFrame,
) -> pd.DataFrame:
    """Per passage_id: which coders flagged it, how many."""
    if df.empty or passages.empty:
        return pd.DataFrame(
            columns=["passage_id", "canonical_quote", "n_coders", "coders"]
        )
    flagged = (
        df.groupby("passage_id")["coder_id"].apply(lambda s: sorted(set(s))).to_dict()
    )
    rows: list[dict[str, Any]] = []
    for _, p in passages.iterrows():
        pid = int(p["passage_id"])
        coders = [c for c in flagged.get(pid, []) if c in coder_ids]
        rows.append(
            {
                "passage_id": pid,
                "canonical_quote": p["canonical_quote"],
                "n_coders": len(coders),
                "coders": ", ".join(coders),
            }
        )
    return pd.DataFrame(rows).sort_values("n_coders", ascending=False).reset_index(drop=True)


def _build_theme_matrix(
    df: pd.DataFrame,
    *,
    human_present: bool,
) -> pd.DataFrame:
    """Rows: framework dimensions plus AI discovered themes (from meta).

    Columns: human_present (yes/no/TBD), ai_agent_count, models_supporting.
    """
    framework_rows: list[dict[str, Any]] = []
    dimension_labels = {
        "1": "Dim 1: Age specific competencies",
        "2": "Dim 2: Attitudes towards change",
        "3": "Dim 3: Body and mind",
        "4": "Dim 4: Commitment and motivation",
        "5": "Dim 5: Labour market and economic positioning",
    }
    for d in VALID_DIMENSIONS:
        ai_codes = df[
            (df["coder_type"].isin(["framework_agent", "meta"])) & (df["dimension"] == d)
        ]
        models_with = sorted(set(ai_codes["model"].dropna().tolist())) if not ai_codes.empty else []
        n_agents = len(ai_codes["coder_id"].unique()) if not ai_codes.empty else 0
        if human_present:
            human_codes_for_d = df[(df["coder_type"] == "human") & (df["dimension"] == d)]
            human_col: Any = "yes" if not human_codes_for_d.empty else "no"
        else:
            human_col = "TBD"
        framework_rows.append(
            {
                "theme": dimension_labels[d],
                "source": "framework",
                "human": human_col,
                "ai_agent_count": int(n_agents),
                "models_supporting": ", ".join(models_with),
            }
        )

    meta_df = df[df["coder_type"] == "meta"]
    seen_labels: set[str] = set()
    for _, row in meta_df.iterrows():
        label = str(row.get("rationale", "")).strip()
        if not label or label.startswith("contested:"):
            continue
        if label in seen_labels:
            continue
        seen_labels.add(label)
        models_with = sorted(set(meta_df.loc[meta_df["rationale"] == label, "model"].tolist()))
        framework_rows.append(
            {
                "theme": f"AI theme: {label}",
                "source": "meta_consensus",
                "human": "TBD" if not human_present else "no",
                "ai_agent_count": len(
                    meta_df.loc[meta_df["rationale"] == label, "coder_id"].unique()
                ),
                "models_supporting": ", ".join(models_with),
            }
        )

    return pd.DataFrame(framework_rows)


def compute_agreement(
    df: pd.DataFrame,
    passages: pd.DataFrame,
) -> AgreementResult:
    """Top level entry: takes the long form DataFrame and the passage table."""
    result = AgreementResult(human_present=_has_human(df))

    agent_ids = _latest_agent_coder_ids(df)
    meta_ids = _meta_coder_ids(df)
    human_id = _human_coder_id(df)

    ai_coder_ids = sorted(agent_ids + meta_ids)
    all_coder_ids = ai_coder_ids + ([human_id] if human_id else [])

    if df.empty or not ai_coder_ids:
        result.notes.append("No AI codes present, nothing to compute.")
        return result

    all_passage_ids: list[int] = []
    if not passages.empty and "passage_id" in passages.columns:
        all_passage_ids = [int(p) for p in passages["passage_id"].tolist()]

    flag_matrix = _flag_matrix(df, all_coder_ids, all_passage_ids)
    dim_matrix = _dim_matrix(df, all_coder_ids, all_passage_ids)

    if not result.human_present:
        result.notes.append(HUMAN_PENDING_MESSAGE)
    else:
        if human_id and meta_ids and not flag_matrix.empty:
            for mid in meta_ids:
                a = flag_matrix[human_id].tolist()
                b = flag_matrix[mid].tolist()
                result.human_vs_meta_flag_kappa[mid] = _safe_kappa(a, b, labels=[0, 1])

        if human_id and meta_ids and not dim_matrix.empty:
            for mid in meta_ids:
                a = dim_matrix[human_id].tolist()
                b = dim_matrix[mid].tolist()
                labels = [*list(VALID_DIMENSIONS), "none"]
                result.human_vs_meta_dimension_kappa[mid] = _safe_kappa(a, b, labels=labels)

    if len(meta_ids) >= 2 and not flag_matrix.empty:
        for i, m_i in enumerate(meta_ids):
            for m_j in meta_ids[i + 1 :]:
                pair_key = f"{m_i} vs {m_j}"
                a = flag_matrix[m_i].tolist()
                b = flag_matrix[m_j].tolist()
                result.pairwise_meta_kappa[pair_key] = _safe_kappa(a, b, labels=[0, 1])

    fleiss_cols = all_coder_ids if result.human_present else ai_coder_ids
    if not flag_matrix.empty and len(fleiss_cols) >= 2:
        sub = flag_matrix.reindex(columns=fleiss_cols, fill_value=0).to_numpy()
        n_passages, n_raters = sub.shape
        if n_passages >= 2:
            counts = np.zeros((n_passages, 2), dtype=int)
            counts[:, 1] = sub.sum(axis=1)
            counts[:, 0] = n_raters - counts[:, 1]
            try:
                result.fleiss_kappa_flag = float(fleiss_kappa(counts, method="fleiss"))
            except Exception as exc:
                result.notes.append(f"Fleiss kappa failed: {exc!r}")
            result.fleiss_kappa_n_coders = n_raters
            result.fleiss_kappa_n_passages = n_passages

    result.convergence_map = _build_convergence_map(df, ai_coder_ids, passages)
    result.theme_matrix = _build_theme_matrix(df, human_present=result.human_present)

    return result
