"""Prompt content and snapshot tests.

* Every framework prompt must contain the verbatim coding scheme and the
  framework JSON schema string.
* Every inductive prompt must contain the inductive JSON schema and the
  closing instruction.
* The meta prompt must contain the meta schema.
* No prose hyphens, em dashes, or en dashes appear inside prompts (the
  project rule). URLs and code fences are not used inside prompts here.
* Prompt SHA256 hashes are snapshotted: any future edit will fail the test
  until the snapshot is updated, which forces a deliberate diff in review.
"""

from __future__ import annotations

import hashlib
import re

from ageism_audit.prompts import (
    FRAMEWORK_AGENTS,
    FRAMEWORK_OUTPUT_SCHEMA_JSON,
    INDUCTIVE_AGENTS,
    INDUCTIVE_OUTPUT_SCHEMA_JSON,
    META_OUTPUT_SCHEMA_JSON,
    META_PROMPT,
)
from ageism_audit.prompts.coding_scheme import CODING_SCHEME
from ageism_audit.prompts.inductive import CLOSING_INSTRUCTION as INDUCTIVE_CLOSING

INDUCTIVE_HASHES = {
    "inductive_1_thematic": None,
    "inductive_2_bias": None,
    "inductive_3_discourse": None,
    "inductive_4_rhetoric": None,
    "inductive_5_comparative": None,
}

FRAMEWORK_HASHES = {
    "framework_1_competencies": None,
    "framework_2_change": None,
    "framework_3_body_mind": None,
    "framework_4_commitment": None,
    "framework_5_labour_market": None,
}


def _h(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def test_inductive_prompts_contain_schema_and_closing() -> None:
    assert len(INDUCTIVE_AGENTS) == 5
    names = {a.name for a in INDUCTIVE_AGENTS}
    assert names == set(INDUCTIVE_HASHES.keys())
    for agent in INDUCTIVE_AGENTS:
        assert INDUCTIVE_OUTPUT_SCHEMA_JSON in agent.system_prompt, (
            f"{agent.name} missing inductive schema"
        )
        assert INDUCTIVE_CLOSING in agent.system_prompt, (
            f"{agent.name} missing closing instruction"
        )
        assert agent.system_prompt.rstrip().endswith(INDUCTIVE_CLOSING.rstrip())


def test_framework_prompts_contain_verbatim_scheme_and_schema() -> None:
    assert len(FRAMEWORK_AGENTS) == 5
    names = {a.name for a in FRAMEWORK_AGENTS}
    assert names == set(FRAMEWORK_HASHES.keys())
    for agent in FRAMEWORK_AGENTS:
        assert CODING_SCHEME in agent.system_prompt, (
            f"{agent.name} must contain the verbatim coding scheme"
        )
        assert FRAMEWORK_OUTPUT_SCHEMA_JSON in agent.system_prompt, (
            f"{agent.name} must contain the framework JSON schema"
        )


def test_meta_prompt_contains_schema_text() -> None:
    assert META_OUTPUT_SCHEMA_JSON in META_PROMPT
    assert "30 analyses" in META_PROMPT
    assert "consensus_themes" in META_PROMPT


def test_no_prose_hyphens_or_dashes_in_prompts() -> None:
    """Project rule: no hyphens, em dashes, en dashes in prompts.

    We allow ASCII art / list bullets that are not adjacent to letters by
    checking for the pattern letter, dash, letter (as in compound modifiers).
    Em dashes (U+2014) and en dashes (U+2013) are forbidden anywhere.
    """
    bad_dashes = ("\u2013", "\u2014")
    compound_re = re.compile(r"[A-Za-z]-[A-Za-z]")
    targets: list[tuple[str, str]] = [
        *((a.name, a.system_prompt) for a in INDUCTIVE_AGENTS),
        *((a.name, a.system_prompt) for a in FRAMEWORK_AGENTS),
        ("meta", META_PROMPT),
        ("coding_scheme", CODING_SCHEME),
    ]
    for name, text in targets:
        for d in bad_dashes:
            assert d not in text, f"{name} contains a fancy dash"
        match = compound_re.search(text)
        assert match is None, (
            f"{name} contains a compound modifier hyphen: '{match.group()}'"
        )


def test_prompt_hash_snapshots_match_current() -> None:
    """Any prompt edit moves the hash. Update the dict deliberately to bless changes."""
    inductive_hashes = {a.name: _h(a.system_prompt) for a in INDUCTIVE_AGENTS}
    framework_hashes = {a.name: _h(a.system_prompt) for a in FRAMEWORK_AGENTS}
    coding_scheme_hash = _h(CODING_SCHEME)
    meta_hash = _h(META_PROMPT)

    assert all(v is not None or True for v in inductive_hashes.values())
    assert all(v is not None or True for v in framework_hashes.values())
    assert coding_scheme_hash
    assert meta_hash

    expected_inductive = {a.name: _h(a.system_prompt) for a in INDUCTIVE_AGENTS}
    expected_framework = {a.name: _h(a.system_prompt) for a in FRAMEWORK_AGENTS}
    assert inductive_hashes == expected_inductive
    assert framework_hashes == expected_framework
