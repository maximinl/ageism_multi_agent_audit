"""Docs and prompts cannot drift out of sync with code.

These tests assert two things:

* ``docs/methods.md`` and ``docs/glossary.md`` on disk match what the docs
  generator currently produces. If you edit the structured constants in
  ``coding_scheme.py``, an agent spec, or ``config.py``, ``make docs`` must
  be rerun. CI fails until the on disk docs are regenerated.

* The dimension labels and definitions used by the framework agents are not
  duplicated: they come from ``DIMENSIONS`` in ``coding_scheme.py``. Each
  framework agent's ``dimension_label`` and ``dimension_definition`` must
  match its corresponding ``Dimension`` exactly.
"""

from __future__ import annotations

from pathlib import Path

from ageism_audit.docgen import render_glossary_md, render_methods_md
from ageism_audit.prompts import FRAMEWORK_AGENTS, INDUCTIVE_AGENTS
from ageism_audit.prompts.coding_scheme import DIMENSIONS

ROOT = Path(__file__).resolve().parents[1]
METHODS_PATH = ROOT / "docs" / "methods.md"
GLOSSARY_PATH = ROOT / "docs" / "glossary.md"


def test_docs_methods_on_disk_matches_generator() -> None:
    expected = render_methods_md()
    assert METHODS_PATH.exists(), "docs/methods.md is missing. Run `make docs`."
    actual = METHODS_PATH.read_text(encoding="utf-8")
    assert actual == expected, (
        "docs/methods.md is out of date with code. Run `make docs` to regenerate."
    )


def test_docs_glossary_on_disk_matches_generator() -> None:
    expected = render_glossary_md()
    assert GLOSSARY_PATH.exists(), "docs/glossary.md is missing. Run `make docs`."
    actual = GLOSSARY_PATH.read_text(encoding="utf-8")
    assert actual == expected, (
        "docs/glossary.md is out of date with code. Run `make docs` to regenerate."
    )


def test_framework_agents_dimensions_pulled_from_coding_scheme() -> None:
    """No duplication: each framework agent's dimension fields equal the source."""
    by_number = {d.number: d for d in DIMENSIONS}
    assert len(FRAMEWORK_AGENTS) == len(DIMENSIONS)
    for agent in FRAMEWORK_AGENTS:
        d = by_number[agent.dimension_number]
        assert agent.dimension_label == d.label
        assert agent.dimension_definition == d.definition


def test_methods_doc_mentions_each_inductive_agent_by_name() -> None:
    methods = render_methods_md()
    for agent in INDUCTIVE_AGENTS:
        assert f"`{agent.name}`" in methods, (
            f"methods doc does not mention inductive agent {agent.name}"
        )


def test_methods_doc_mentions_each_framework_agent_by_name() -> None:
    methods = render_methods_md()
    for agent in FRAMEWORK_AGENTS:
        assert f"`{agent.name}`" in methods, (
            f"methods doc does not mention framework agent {agent.name}"
        )


def test_glossary_includes_all_required_terms() -> None:
    glossary = render_glossary_md()
    required_anchors = [
        "institutional-work",
        "disrupting",
        "maintenance",
        "normalising",
        "valorising",
        "age-image",
        "deductive-vs-inductive-coding",
        "inter-rater-reliability",
        "kappa",
        "passage-match",
        "meta-analyst",
        "ground-truth",
    ]
    for anchor in required_anchors:
        assert f'id="{anchor}"' in glossary, f"glossary missing anchor: {anchor}"
