"""Three level institutional work coding scheme, held as structured data.

The structured constants ``DIMENSIONS``, ``FORMS``, and ``MECHANISMS`` are the
single source of truth. The verbatim text in ``CODING_SCHEME`` is rendered from
them, byte for byte identical to the previous hand written string. Both the
prompts module and the docs generator read from these structures, so the doc
and the code cannot drift apart.

Edit the structured constants. Never edit ``CODING_SCHEME`` directly.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Dimension:
    number: str
    label: str
    definition: str


@dataclass(frozen=True)
class Form:
    label: str
    definition: str


@dataclass(frozen=True)
class Mechanism:
    code: str
    label: str
    definition: str
    parent_form: str


DIMENSIONS: tuple[Dimension, ...] = (
    Dimension(
        number="1",
        label="Age specific competencies",
        definition=(
            "how speakers talk about older workers' skills, experience, "
            "knowledge, and capabilities."
        ),
    ),
    Dimension(
        number="2",
        label="Attitudes towards change",
        definition=(
            "whether older workers are portrayed as embracing or resisting change."
        ),
    ),
    Dimension(
        number="3",
        label="Body and mind",
        definition=(
            "how speakers discuss older workers' physical and mental health."
        ),
    ),
    Dimension(
        number="4",
        label="Commitment and motivation",
        definition=(
            "references to older workers' loyalty, team commitment, and dedication."
        ),
    ),
    Dimension(
        number="5",
        label="Labour market and economic positioning",
        definition=(
            "whether older workers are framed as supporting the economy and labour "
            "market or as blocking younger workers' careers."
        ),
    ),
)


FORMS: tuple[Form, ...] = (
    Form(
        label="Disrupting",
        definition=(
            "rhetoric that challenges or dismantles the status quo "
            "(here, the early retirement paradigm)."
        ),
    ),
    Form(
        label="Maintenance",
        definition="rhetoric that supports or defends the status quo.",
    ),
)


MECHANISMS: tuple[Mechanism, ...] = (
    Mechanism(
        code="A1",
        label="Disassociating moral foundations",
        definition="challenges the moral case for the status quo.",
        parent_form="Disrupting",
    ),
    Mechanism(
        code="A2",
        label="Undermining assumptions and beliefs",
        definition="disputes taken for granted assumptions about older workers.",
        parent_form="Disrupting",
    ),
    Mechanism(
        code="B1",
        label="Normalising",
        definition="reinforces a shared agreement supporting the status quo.",
        parent_form="Maintenance",
    ),
    Mechanism(
        code="B2",
        label="Valorising",
        definition=(
            "presents an exception that reinforces the rule "
            "(e.g. the unusually fit 60 year old)."
        ),
        parent_form="Maintenance",
    ),
    Mechanism(
        code="B3",
        label="Reinforcing moral foundations",
        definition="re emphasises the moral justification for the status quo.",
        parent_form="Maintenance",
    ),
    Mechanism(
        code="B4",
        label="Restoration",
        definition="argues for returning weakened elements of the status quo.",
        parent_form="Maintenance",
    ),
    Mechanism(
        code="B5",
        label="Reversing",
        definition=(
            "attacks the alternative paradigm rather than just defending the current one."
        ),
        parent_form="Maintenance",
    ),
)


def _render_coding_scheme() -> str:
    """Render the verbatim coding scheme string from the structured constants."""
    parts: list[str] = []
    parts.append("THREE LEVEL INSTITUTIONAL WORK CODING SCHEME")
    parts.append("")
    parts.append("Level 1, five dimensions of age related institutional work:")
    parts.append("")
    for d in DIMENSIONS:
        parts.append(f"{d.number}. {d.label}: {d.definition}")
    parts.append("")
    parts.append("Level 2, form of institutional work:")
    parts.append("")
    for f in FORMS:
        parts.append(f"{f.label}: {f.definition}")
    parts.append("")
    parts.append("Level 3, rhetorical mechanisms.")
    parts.append("")
    parents = ("Disrupting", "Maintenance")
    for i, parent in enumerate(parents):
        parts.append(f"Under {parent}:")
        for m in MECHANISMS:
            if m.parent_form == parent:
                parts.append(f"{m.code} {m.label}: {m.definition}")
        if i < len(parents) - 1:
            parts.append("")
    return "\n".join(parts) + "\n"


CODING_SCHEME: str = _render_coding_scheme()


VALID_DIMENSIONS: tuple[str, ...] = tuple(d.number for d in DIMENSIONS)
VALID_LEVEL_2_FORMS: tuple[str, ...] = tuple(f.label for f in FORMS)
VALID_LEVEL_3_MECHANISMS: tuple[str, ...] = tuple(m.code for m in MECHANISMS)
