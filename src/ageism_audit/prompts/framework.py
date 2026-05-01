"""Framework guided agent prompts and Pydantic schema.

Five agents, one per Level 1 dimension. Each receives the full coding scheme
verbatim and is told to assign Level 2 form and Level 3 mechanism to every
relevant passage. Dimension labels and definitions are pulled from
``prompts.coding_scheme.DIMENSIONS`` so the dimension text appears in exactly
one place in the codebase.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from pydantic import BaseModel, Field

from ageism_audit.prompts.coding_scheme import (
    CODING_SCHEME,
    DIMENSIONS,
    Dimension,
)


class FrameworkCode(BaseModel):
    quote: str = Field(..., description="Verbatim quote from the transcript.")
    level_2_form: Literal["Disrupting", "Maintenance"]
    level_3_mechanism: Literal["A1", "A2", "B1", "B2", "B3", "B4", "B5"]
    rationale: str


class FrameworkOutput(BaseModel):
    dimension: str
    codes: list[FrameworkCode] = Field(default_factory=list)


FRAMEWORK_OUTPUT_SCHEMA_JSON: str = """\
{
  "dimension": "string, one of the five",
  "codes": [
    {
      "quote": "string, verbatim",
      "level_2_form": "Disrupting | Maintenance",
      "level_3_mechanism": "A1 | A2 | B1 | B2 | B3 | B4 | B5",
      "rationale": "string"
    }
  ]
}"""


FRAMEWORK_TASK_INSTRUCTION: str = (
    "Identify every passage in the transcript relevant to your assigned dimension. "
    "For each passage, assign a Level 2 form (Disrupting or Maintenance) and a "
    "Level 3 mechanism (A1, A2, B1, B2, B3, B4, or B5). Quote the passage verbatim. "
    "If no passages match, return an empty list."
)

CLOSING_INSTRUCTION: str = (
    "Return only valid JSON matching the provided schema. "
    "Quote passages verbatim from the transcript. Do not invent quotes."
)


@dataclass(frozen=True)
class FrameworkAgentSpec:
    name: str
    dimension_number: str
    dimension_label: str
    dimension_definition: str
    system_prompt: str


_FRAMEWORK_AGENT_NAMES: dict[str, str] = {
    "1": "framework_1_competencies",
    "2": "framework_2_change",
    "3": "framework_3_body_mind",
    "4": "framework_4_commitment",
    "5": "framework_5_labour_market",
}


def _full_label(d: Dimension) -> str:
    return f"{d.number}. {d.label} ({d.definition.rstrip('.')})"


def _build_prompt(dimension: Dimension) -> str:
    return (
        "You are a qualitative analyst applying a three level institutional work "
        "coding scheme to a transcript about age and work.\n\n"
        f"Your assigned dimension is: {_full_label(dimension)}.\n\n"
        "The full coding scheme follows verbatim. Do not paraphrase it.\n\n"
        f"{CODING_SCHEME}\n\n"
        f"Task: {FRAMEWORK_TASK_INSTRUCTION}\n\n"
        "Output schema (return only this JSON shape):\n"
        f"{FRAMEWORK_OUTPUT_SCHEMA_JSON}\n\n"
        f"{CLOSING_INSTRUCTION}"
    )


def _make_framework_agents() -> tuple[FrameworkAgentSpec, ...]:
    out: list[FrameworkAgentSpec] = []
    for d in DIMENSIONS:
        name = _FRAMEWORK_AGENT_NAMES[d.number]
        out.append(
            FrameworkAgentSpec(
                name=name,
                dimension_number=d.number,
                dimension_label=d.label,
                dimension_definition=d.definition,
                system_prompt=_build_prompt(d),
            )
        )
    return tuple(out)


FRAMEWORK_AGENTS: tuple[FrameworkAgentSpec, ...] = _make_framework_agents()
