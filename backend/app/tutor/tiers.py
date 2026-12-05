"""Tiered hints, decided in code (the prompt only says what a tier allows).

BASIC (Stage 1): "More hints" moves up one tier (max 3); "New question"
resets to tier 1 and starts a new question number; a plain follow-up keeps
the current tier.
"""

from typing import Literal

Action = Literal["ask", "more_hints", "new_question"]
MAX_TIER = 3


def next_state(tier: int, question_no: int, action: Action) -> tuple[int, int]:
    """Returns (tier, question_no) to use for this turn."""
    if action == "new_question":
        return 1, question_no + 1
    if action == "more_hints":
        return min(tier + 1, MAX_TIER), question_no
    return max(1, min(tier, MAX_TIER)), question_no
