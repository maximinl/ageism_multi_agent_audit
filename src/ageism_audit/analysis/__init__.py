"""Post run analysis: normalise, match passages, compute agreement, visualise."""

from ageism_audit.analysis.agreement import compute_agreement
from ageism_audit.analysis.normalise import build_long_form
from ageism_audit.analysis.passage_match import assign_passage_ids
from ageism_audit.analysis.visualise import render_figures

__all__ = [
    "assign_passage_ids",
    "build_long_form",
    "compute_agreement",
    "render_figures",
]
