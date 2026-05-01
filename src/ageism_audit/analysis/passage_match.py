"""Cluster quotes that refer to the same underlying passage.

Uses rapidfuzz token_set_ratio with a configurable threshold (default 85).
Greedy single pass: each new quote either joins the cluster of its best match
above threshold, or starts a new cluster.
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd
from rapidfuzz import fuzz

from ageism_audit.config import PASSAGE_MATCH_THRESHOLD


@dataclass
class PassageTable:
    df: pd.DataFrame


def _norm(text: str) -> str:
    return " ".join(text.lower().split())


def assign_passage_ids(
    df: pd.DataFrame,
    *,
    threshold: int = PASSAGE_MATCH_THRESHOLD,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Add a ``passage_id`` column. Return (df_with_ids, passage_table_df).

    passage_table_df has columns: passage_id, canonical_quote, member_count.
    """
    if df.empty:
        out = df.copy()
        out["passage_id"] = pd.Series(dtype="Int64")
        return out, pd.DataFrame(columns=["passage_id", "canonical_quote", "member_count"])

    quotes = df["quote"].astype(str).tolist()
    n = len(quotes)
    cluster_ids: list[int] = [-1] * n
    canonicals: list[str] = []
    norms: list[str] = []

    for i, q in enumerate(quotes):
        nq = _norm(q)
        if not nq:
            cluster_ids[i] = -1
            continue
        best_id = -1
        best_score = 0.0
        for cid, c_norm in enumerate(norms):
            score = fuzz.token_set_ratio(nq, c_norm)
            if score > best_score:
                best_score = score
                best_id = cid
        if best_id >= 0 and best_score >= threshold:
            cluster_ids[i] = best_id
        else:
            new_id = len(canonicals)
            canonicals.append(q)
            norms.append(nq)
            cluster_ids[i] = new_id

    out = df.copy()
    out["passage_id"] = pd.Series(cluster_ids, dtype="Int64")

    counts = (
        out[out["passage_id"] >= 0]
        .groupby("passage_id")
        .size()
        .reset_index(name="member_count")
    )
    table = pd.DataFrame(
        {
            "passage_id": list(range(len(canonicals))),
            "canonical_quote": canonicals,
        }
    )
    table = table.merge(counts, on="passage_id", how="left").fillna({"member_count": 0})
    table["member_count"] = table["member_count"].astype(int)
    return out, table
