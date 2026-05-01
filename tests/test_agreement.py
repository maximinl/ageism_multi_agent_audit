"""Agreement metrics: tiny hand built fixture, kappas verified by hand calculation.

Hand calculation
----------------

Three passages, three coders: human, claude:meta, gpt:meta.

passage 0: human flags, claude flags, gpt flags
passage 1: human flags, claude flags, gpt does not flag
passage 2: nobody flags

Cohen kappa (binary flag vs not):

human vs claude:meta:  matrix is (1,1), (1,1), (0,0).  Po = 1.  kappa = 1.
human vs gpt:meta   :  matrix is (1,1), (1,0), (0,0).  Po = 2/3.
                                                      Marginals: human 2/3 yes,
                                                      gpt 1/3 yes.
                                                      Pe = (2/3)(1/3) +
                                                           (1/3)(2/3) = 4/9.
                                                      kappa = (2/3 - 4/9) /
                                                              (1 - 4/9)
                                                            = (2/9) / (5/9)
                                                            = 0.4
claude:meta vs gpt:meta : same shape as human vs gpt:meta, kappa = 0.4
"""

from __future__ import annotations

import math

import pandas as pd

from ageism_audit.analysis.agreement import compute_agreement


def _row(
    *,
    coder_id: str,
    coder_type: str,
    passage_id: int,
    quote: str,
    model: str = "",
    agent_name: str = "",
    run_index: int = 0,
    dimension: str = "",
) -> dict:
    return {
        "transcript_id": "t",
        "coder_id": coder_id,
        "coder_type": coder_type,
        "model": model,
        "agent_name": agent_name,
        "run_index": run_index,
        "quote": quote,
        "dimension": dimension,
        "level_2_form": "",
        "level_3_mechanism": "",
        "rationale": "",
        "passage_id": passage_id,
    }


def _build_fixture(*, with_human: bool) -> tuple[pd.DataFrame, pd.DataFrame]:
    rows: list[dict] = []
    if with_human:
        rows.append(_row(coder_id="human", coder_type="human", passage_id=0, quote="q0"))
        rows.append(_row(coder_id="human", coder_type="human", passage_id=1, quote="q1"))

    rows.append(
        _row(
            coder_id="claude:meta",
            coder_type="meta",
            model="claude",
            agent_name="meta",
            passage_id=0,
            quote="q0",
        )
    )
    rows.append(
        _row(
            coder_id="claude:meta",
            coder_type="meta",
            model="claude",
            agent_name="meta",
            passage_id=1,
            quote="q1",
        )
    )

    rows.append(
        _row(
            coder_id="gpt:meta",
            coder_type="meta",
            model="gpt",
            agent_name="meta",
            passage_id=0,
            quote="q0",
        )
    )

    df = pd.DataFrame(rows)

    passages = pd.DataFrame(
        [
            {"passage_id": 0, "canonical_quote": "q0", "member_count": 3 if with_human else 2},
            {"passage_id": 1, "canonical_quote": "q1", "member_count": 2 if with_human else 1},
            {"passage_id": 2, "canonical_quote": "q2", "member_count": 0},
        ]
    )
    return df, passages


def test_human_vs_meta_kappa_matches_hand_calculation() -> None:
    df, passages = _build_fixture(with_human=True)
    result = compute_agreement(df, passages)

    assert result.human_present is True

    hk = result.human_vs_meta_flag_kappa
    assert math.isclose(hk["claude:meta"], 1.0, rel_tol=1e-9, abs_tol=1e-9)
    assert math.isclose(hk["gpt:meta"], 0.4, rel_tol=1e-9, abs_tol=1e-9)


def test_pairwise_meta_kappa_matches_hand_calculation() -> None:
    df, passages = _build_fixture(with_human=True)
    result = compute_agreement(df, passages)

    pmk = result.pairwise_meta_kappa
    assert "claude:meta vs gpt:meta" in pmk
    assert math.isclose(
        pmk["claude:meta vs gpt:meta"], 0.4, rel_tol=1e-9, abs_tol=1e-9
    )


def test_skip_human_kappa_when_human_absent() -> None:
    df, passages = _build_fixture(with_human=False)
    result = compute_agreement(df, passages)

    assert result.human_present is False
    assert result.human_vs_meta_flag_kappa == {}
    assert result.human_vs_meta_dimension_kappa == {}
    assert any("Human codes not yet supplied" in note for note in result.notes)
    assert "claude:meta vs gpt:meta" in result.pairwise_meta_kappa


def test_fleiss_kappa_runs_with_two_or_more_meta_coders() -> None:
    df, passages = _build_fixture(with_human=True)
    result = compute_agreement(df, passages)
    assert result.fleiss_kappa_n_coders >= 2
    assert result.fleiss_kappa_n_passages >= 2
    assert result.fleiss_kappa_flag is not None


def test_theme_matrix_has_five_framework_rows_and_human_column() -> None:
    df, passages = _build_fixture(with_human=False)
    result = compute_agreement(df, passages)
    matrix = result.theme_matrix
    framework_rows = matrix[matrix["source"] == "framework"]
    assert len(framework_rows) == 5
    assert (framework_rows["human"] == "TBD").all()
