"""Prompt strings (module level constants) and Pydantic schemas.

All prompts live here as immutable constants. Pipeline code never builds prompt
text inline; it imports these constants. This makes prompt edits show up in
git diffs and in the snapshot tests in tests/test_prompts.py.
"""

from ageism_audit.prompts.coding_scheme import CODING_SCHEME
from ageism_audit.prompts.framework import (
    FRAMEWORK_AGENTS,
    FRAMEWORK_OUTPUT_SCHEMA_JSON,
    FrameworkAgentSpec,
)
from ageism_audit.prompts.inductive import (
    INDUCTIVE_AGENTS,
    INDUCTIVE_OUTPUT_SCHEMA_JSON,
    InductiveAgentSpec,
)
from ageism_audit.prompts.meta import META_OUTPUT_SCHEMA_JSON, META_PROMPT

__all__ = [
    "CODING_SCHEME",
    "FRAMEWORK_AGENTS",
    "FRAMEWORK_OUTPUT_SCHEMA_JSON",
    "INDUCTIVE_AGENTS",
    "INDUCTIVE_OUTPUT_SCHEMA_JSON",
    "META_OUTPUT_SCHEMA_JSON",
    "META_PROMPT",
    "FrameworkAgentSpec",
    "InductiveAgentSpec",
]
