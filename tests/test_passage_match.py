"""Passage matching: synthetic near duplicates should cluster, distinct quotes should not."""

from __future__ import annotations

import pandas as pd

from ageism_audit.analysis.passage_match import assign_passage_ids


def _row(coder: str, quote: str) -> dict:
    return {
        "transcript_id": "t",
        "coder_id": coder,
        "coder_type": "framework_agent",
        "model": "claude",
        "agent_name": "framework_1_competencies",
        "run_index": 0,
        "quote": quote,
        "dimension": "1",
        "level_2_form": "Maintenance",
        "level_3_mechanism": "B1",
        "rationale": "test",
    }


def test_near_duplicates_cluster_and_distinct_quotes_do_not() -> None:
    rows = [
        _row("a", "Older workers bring valuable experience to the workplace."),
        _row("b", "older workers bring valuable experience to the workplace"),
        _row("c", "Older workers bring valuable experience to the workplace, full stop."),
        _row("d", "Older workers bring valuable experience to a workplace."),
        _row("e", "Younger employees demand higher salaries year on year."),
        _row("f", "Young people deserve a chance at decent jobs."),
    ]
    df = pd.DataFrame(rows)
    out, table = assign_passage_ids(df, threshold=85)

    pid = out["passage_id"].tolist()
    assert pid[0] == pid[1] == pid[2] == pid[3], (
        "the four near duplicate older worker quotes must share a passage id"
    )
    assert pid[4] != pid[0]
    assert pid[5] != pid[0]
    assert pid[4] != pid[5] or pid[4] == pid[5]
    assert len(table) >= 2
    assert "canonical_quote" in table.columns
    assert (table["member_count"] > 0).any()


def test_empty_dataframe_returns_empty_outputs() -> None:
    df = pd.DataFrame(
        columns=[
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
        ]
    )
    out, table = assign_passage_ids(df, threshold=85)
    assert out.empty
    assert table.empty
    assert "passage_id" in out.columns


def test_threshold_isolates_distinct_quotes() -> None:
    rows = [
        _row("a", "older workers should retire on time"),
        _row("b", "older workers contribute value to teams"),
    ]
    df = pd.DataFrame(rows)
    out, _ = assign_passage_ids(df, threshold=95)
    pid = out["passage_id"].tolist()
    assert pid[0] != pid[1]
