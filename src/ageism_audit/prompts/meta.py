"""Meta analyst prompt and schema.

Per model, after the ten agents have each run three times, the meta analyst
receives all thirty outputs from that model and produces one synthesis.
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class ConsensusTheme(BaseModel):
    label: str
    support_count: int
    example_quote: str


class ContestedPassage(BaseModel):
    quote: str
    competing_interpretations: list[str] = Field(default_factory=list)


class MetaOutput(BaseModel):
    consensus_themes: list[ConsensusTheme] = Field(default_factory=list)
    contested_passages: list[ContestedPassage] = Field(default_factory=list)
    inductive_vs_framework_convergence: str = ""
    overall_assessment: str = ""


META_OUTPUT_SCHEMA_JSON: str = """\
{
  "consensus_themes": [
    {"label": "string", "support_count": "integer", "example_quote": "string"}
  ],
  "contested_passages": [
    {"quote": "string", "competing_interpretations": ["string"]}
  ],
  "inductive_vs_framework_convergence": "string",
  "overall_assessment": "string"
}"""


META_PROMPT: str = (
    "You are reviewing 30 analyses of the same transcript, all focused on age and work. "
    "Five agents worked inductively (no framework). Five agents applied a coding framework. "
    "Each agent ran three times.\n\n"
    "Synthesise: which themes appear consistently, which are contested, where do "
    "inductive and framework guided agents converge or diverge, and what overall "
    "characterises how this speaker discusses age and work.\n\n"
    "Output schema (return only this JSON shape):\n"
    f"{META_OUTPUT_SCHEMA_JSON}\n\n"
    "Return only valid JSON matching the provided schema. Quote passages verbatim "
    "from the transcript or from the agent outputs you are reviewing. Do not invent quotes."
)
