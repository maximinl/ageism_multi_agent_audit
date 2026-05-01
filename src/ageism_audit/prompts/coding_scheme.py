"""Three level institutional work coding scheme, held verbatim.

The pipeline must never paraphrase this string when sending to agents.
Tests assert that the verbatim string appears in every framework prompt and in
the meta prompt for context. Edit with care.
"""

from __future__ import annotations

CODING_SCHEME: str = """\
THREE LEVEL INSTITUTIONAL WORK CODING SCHEME

Level 1, five dimensions of age related institutional work:

1. Age specific competencies: how speakers talk about older workers' skills, experience, knowledge, and capabilities.
2. Attitudes towards change: whether older workers are portrayed as embracing or resisting change.
3. Body and mind: how speakers discuss older workers' physical and mental health.
4. Commitment and motivation: references to older workers' loyalty, team commitment, and dedication.
5. Labour market and economic positioning: whether older workers are framed as supporting the economy and labour market or as blocking younger workers' careers.

Level 2, form of institutional work:

Disrupting: rhetoric that challenges or dismantles the status quo (here, the early retirement paradigm).
Maintenance: rhetoric that supports or defends the status quo.

Level 3, rhetorical mechanisms.

Under Disrupting:
A1 Disassociating moral foundations: challenges the moral case for the status quo.
A2 Undermining assumptions and beliefs: disputes taken for granted assumptions about older workers.

Under Maintenance:
B1 Normalising: reinforces a shared agreement supporting the status quo.
B2 Valorising: presents an exception that reinforces the rule (e.g. the unusually fit 60 year old).
B3 Reinforcing moral foundations: re emphasises the moral justification for the status quo.
B4 Restoration: argues for returning weakened elements of the status quo.
B5 Reversing: attacks the alternative paradigm rather than just defending the current one.
"""


VALID_DIMENSIONS: tuple[str, ...] = ("1", "2", "3", "4", "5")
VALID_LEVEL_2_FORMS: tuple[str, ...] = ("Disrupting", "Maintenance")
VALID_LEVEL_3_MECHANISMS: tuple[str, ...] = ("A1", "A2", "B1", "B2", "B3", "B4", "B5")
