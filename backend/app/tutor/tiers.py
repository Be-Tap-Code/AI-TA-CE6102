"""Tiered hints, decided in code (the prompt only says what a tier allows).

Buttons (BASIC): "More hints" moves up one tier (max 3); "New question" resets
to tier 1 and starts a new question number; a plain follow-up ("ask") keeps
the current tier.

ADVANCED: a plain "ask" is also adjusted from the planner's reading of the dialogue:
  same problem + stuck + no progress -> tier + 1 (max 3)
  a different problem                -> new question (tier 1, question_no + 1)
  anything else                      -> unchanged
At most one step per turn; the buttons are never overridden.
With AITA_AUTO_TIER_ENABLED=false the plan is ignored (buttons only, like the Stage 1 BASIC TA),
for the before/after evaluation.
"""

from dataclasses import dataclass
from typing import Literal

from app.config import settings

Action = Literal["ask", "more_hints", "new_question"]
MAX_TIER = 3


@dataclass(frozen=True)
class StateDecision:
    tier: int
    question_no: int
    auto: bool = False  # the tier / question changed by the planner, not by a button
    reason: str = ""  # button | stuck_no_progress | new_problem | at_max_tier | progress | ""

    def to_dict(self) -> dict:
        return {"tier": self.tier, "question_no": self.question_no, "auto_escalated": self.auto, "reason": self.reason}


def decide_state(tier: int, question_no: int, action: Action, plan=None) -> StateDecision:
    """`plan` is a TurnAnalysis (or None: no planner / first message): only read, never required."""
    tier = max(1, min(tier, MAX_TIER))
    if action == "new_question":
        return StateDecision(1, question_no + 1, False, "button")
    if action == "more_hints":
        return StateDecision(min(tier + 1, MAX_TIER), question_no, False, "button")
    if plan is None or plan.kind == "chitchat" or not settings.auto_tier_enabled:
        return StateDecision(tier, question_no)
    if not plan.same_problem:
        return StateDecision(1, question_no + 1, True, "new_problem")
    if plan.progress:
        return StateDecision(tier, question_no, False, "progress")
    if plan.stuck:
        if tier >= MAX_TIER:
            return StateDecision(tier, question_no, False, "at_max_tier")
        return StateDecision(tier + 1, question_no, True, "stuck_no_progress")
    return StateDecision(tier, question_no)


def next_state(tier: int, question_no: int, action: Action, plan=None) -> tuple[int, int]:
    """Returns (tier, question_no) to use for this turn."""
    d = decide_state(tier, question_no, action, plan)
    return d.tier, d.question_no
