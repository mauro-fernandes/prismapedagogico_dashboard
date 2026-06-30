"""Future scoring helpers.

The current dashboard does not perform answer-key correction because the input
CSV already contains question-by-question correctness. The code path is kept as
a disabled-by-default module for later pairing workflows.
"""

from __future__ import annotations

ENABLE_SCORING = False


def compute_scores(*args, **kwargs):
    """Placeholder for future score calculation workflows."""

    raise NotImplementedError(
        "Scoring is disabled by default. This module is reserved for future use."
    )
