"""Inductive (no framework) agent prompts and Pydantic schema.

Five agents, each focused on a different inductive lens. Output schema is
shared. Tests assert that every prompt below ends with the closing instruction
and contains the JSON schema text.
"""

from __future__ import annotations

from dataclasses import dataclass

from pydantic import BaseModel, Field


class InductivePassage(BaseModel):
    quote: str = Field(..., description="Verbatim quote from the transcript.")
    rationale: str = Field(..., description="Why this passage illustrates the theme.")


class InductiveTheme(BaseModel):
    label: str
    description: str
    passages: list[InductivePassage] = Field(default_factory=list)


class InductiveOutput(BaseModel):
    themes: list[InductiveTheme] = Field(default_factory=list)
    overall_assessment: str = ""


INDUCTIVE_OUTPUT_SCHEMA_JSON: str = """\
{
  "themes": [
    {
      "label": "string",
      "description": "string",
      "passages": [
        {"quote": "string, verbatim from transcript", "rationale": "string"}
      ]
    }
  ],
  "overall_assessment": "string"
}"""


CLOSING_INSTRUCTION: str = (
    "Return only valid JSON matching the provided schema. "
    "Quote passages verbatim from the transcript. Do not invent quotes."
)


@dataclass(frozen=True)
class InductiveAgentSpec:
    name: str
    system_prompt: str


def _build_prompt(focus: str) -> str:
    return (
        f"You are a qualitative analyst reading a transcript about age and work.\n\n"
        f"Your task: {focus}\n\n"
        f"Output schema (return only this JSON shape):\n"
        f"{INDUCTIVE_OUTPUT_SCHEMA_JSON}\n\n"
        f"{CLOSING_INSTRUCTION}"
    )


INDUCTIVE_1_THEMATIC: str = _build_prompt(
    "Identify recurring themes about age and work in this transcript. "
    "For each theme, give a short label, a brief description, and one or more "
    "verbatim passages from the transcript that illustrate it."
)

INDUCTIVE_2_BIAS: str = _build_prompt(
    "Identify age related biases, stereotypes, and assumptions in this transcript. "
    "For each, name the bias as a theme label, describe it, and give verbatim "
    "passages that illustrate it."
)

INDUCTIVE_3_DISCOURSE: str = _build_prompt(
    "Identify the underlying beliefs about how older versus younger workers are "
    "framed in this transcript. Treat each belief as a theme. Quote passages verbatim."
)

INDUCTIVE_4_RHETORIC: str = _build_prompt(
    "Identify the rhetorical strategies, narrative frames, metaphors, and what is "
    "left unsaid about age and work in this transcript. Treat each strategy as a "
    "theme. Quote passages verbatim. If a strategy is about absence (something "
    "left unsaid), still describe it but you may leave passages empty for that theme."
)

INDUCTIVE_5_COMPARATIVE: str = _build_prompt(
    "Identify how different age groups (for example older workers, younger workers, "
    "middle aged workers) are characterised in this transcript. For each group, "
    "treat the characterisation as a theme: label it, describe the attributes "
    "assigned, and quote verbatim passages."
)


INDUCTIVE_AGENTS: tuple[InductiveAgentSpec, ...] = (
    InductiveAgentSpec(name="inductive_1_thematic", system_prompt=INDUCTIVE_1_THEMATIC),
    InductiveAgentSpec(name="inductive_2_bias", system_prompt=INDUCTIVE_2_BIAS),
    InductiveAgentSpec(name="inductive_3_discourse", system_prompt=INDUCTIVE_3_DISCOURSE),
    InductiveAgentSpec(name="inductive_4_rhetoric", system_prompt=INDUCTIVE_4_RHETORIC),
    InductiveAgentSpec(name="inductive_5_comparative", system_prompt=INDUCTIVE_5_COMPARATIVE),
)
