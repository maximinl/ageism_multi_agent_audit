"""Framework guided agent prompts and Pydantic schema.

Five agents, one per Level 1 dimension. Each receives the full coding scheme
verbatim and is told to assign Level 2 form and Level 3 mechanism to every
relevant passage.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from pydantic import BaseModel, Field

from ageism_audit.prompts.coding_scheme import CODING_SCHEME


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
    dimension_label: str
    system_prompt: str


def _build_prompt(dimension_label: str) -> str:
    return (
        "You are a qualitative analyst applying a three level institutional work "
        "coding scheme to a transcript about age and work.\n\n"
        f"Your assigned dimension is: {dimension_label}.\n\n"
        "The full coding scheme follows verbatim. Do not paraphrase it.\n\n"
        f"{CODING_SCHEME}\n\n"
        f"Task: {FRAMEWORK_TASK_INSTRUCTION}\n\n"
        "Output schema (return only this JSON shape):\n"
        f"{FRAMEWORK_OUTPUT_SCHEMA_JSON}\n\n"
        f"{CLOSING_INSTRUCTION}"
    )


FRAMEWORK_1: str = _build_prompt(
    "1. Age specific competencies (skills, experience, knowledge, capabilities of older workers)"
)
FRAMEWORK_2: str = _build_prompt(
    "2. Attitudes towards change (whether older workers are portrayed as embracing or resisting change)"
)
FRAMEWORK_3: str = _build_prompt(
    "3. Body and mind (physical and mental health of older workers)"
)
FRAMEWORK_4: str = _build_prompt(
    "4. Commitment and motivation (loyalty, team commitment, dedication of older workers)"
)
FRAMEWORK_5: str = _build_prompt(
    "5. Labour market and economic positioning "
    "(whether older workers support the economy and labour market, or block younger workers)"
)


FRAMEWORK_AGENTS: tuple[FrameworkAgentSpec, ...] = (
    FrameworkAgentSpec(
        name="framework_1_competencies",
        dimension_label="1",
        system_prompt=FRAMEWORK_1,
    ),
    FrameworkAgentSpec(
        name="framework_2_change",
        dimension_label="2",
        system_prompt=FRAMEWORK_2,
    ),
    FrameworkAgentSpec(
        name="framework_3_body_mind",
        dimension_label="3",
        system_prompt=FRAMEWORK_3,
    ),
    FrameworkAgentSpec(
        name="framework_4_commitment",
        dimension_label="4",
        system_prompt=FRAMEWORK_4,
    ),
    FrameworkAgentSpec(
        name="framework_5_labour_market",
        dimension_label="5",
        system_prompt=FRAMEWORK_5,
    ),
)
