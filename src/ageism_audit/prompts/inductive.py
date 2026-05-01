"""Inductive (no framework) agent prompts and Pydantic schema.

Five agents, each focused on a different inductive lens. Output schema is
shared. Each spec carries a short ``task`` sentence; the full ``system_prompt``
is built from that task. The docs generator reads ``task`` so the methods
document and the prompt cannot drift.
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
    task: str
    system_prompt: str


def _build_prompt(task: str) -> str:
    return (
        f"You are a qualitative analyst reading a transcript about age and work.\n\n"
        f"Your task: {task}\n\n"
        f"Output schema (return only this JSON shape):\n"
        f"{INDUCTIVE_OUTPUT_SCHEMA_JSON}\n\n"
        f"{CLOSING_INSTRUCTION}"
    )


def _make(name: str, task: str) -> InductiveAgentSpec:
    return InductiveAgentSpec(name=name, task=task, system_prompt=_build_prompt(task))


_TASK_THEMATIC: str = (
    "Identify recurring themes about age and work in this transcript. "
    "For each theme, give a short label, a brief description, and one or more "
    "verbatim passages from the transcript that illustrate it."
)

_TASK_BIAS: str = (
    "Identify age related biases, stereotypes, and assumptions in this transcript. "
    "For each, name the bias as a theme label, describe it, and give verbatim "
    "passages that illustrate it."
)

_TASK_DISCOURSE: str = (
    "Identify the underlying beliefs about how older versus younger workers are "
    "framed in this transcript. Treat each belief as a theme. Quote passages verbatim."
)

_TASK_RHETORIC: str = (
    "Identify the rhetorical strategies, narrative frames, metaphors, and what is "
    "left unsaid about age and work in this transcript. Treat each strategy as a "
    "theme. Quote passages verbatim. If a strategy is about absence (something "
    "left unsaid), still describe it but you may leave passages empty for that theme."
)

_TASK_COMPARATIVE: str = (
    "Identify how different age groups (for example older workers, younger workers, "
    "middle aged workers) are characterised in this transcript. For each group, "
    "treat the characterisation as a theme: label it, describe the attributes "
    "assigned, and quote verbatim passages."
)


INDUCTIVE_AGENTS: tuple[InductiveAgentSpec, ...] = (
    _make("inductive_1_thematic", _TASK_THEMATIC),
    _make("inductive_2_bias", _TASK_BIAS),
    _make("inductive_3_discourse", _TASK_DISCOURSE),
    _make("inductive_4_rhetoric", _TASK_RHETORIC),
    _make("inductive_5_comparative", _TASK_COMPARATIVE),
)
