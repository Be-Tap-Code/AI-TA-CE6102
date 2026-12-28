"""CRITIC and REWRITER agents (second Qwen3-8B instance, the "judge").

After the tutor drafts a reply and the deterministic code checks pass, the critic reads the draft
WITH the task context (tier rule, sources, previous replies, student code, plan) and judges what
line counting cannot: does it hand over a complete solution (even split into small pieces), is any
claim wrong or ungrounded, does it break the tier rule, does it repeat earlier points. If it asks for
a rewrite, the rewriter turns the draft into a correct hint at the same tier (never just a refusal).

Both use the judge endpoint and fall back to the tutor endpoint (same model) when it is down.
Everything here is best-effort: on failure the functions return None and the pipeline keeps the draft.
"""

import contextvars
import logging
import re
from dataclasses import asdict, dataclass, field

from app import llm
from app.config import settings
from app.endpoint import EndpointUnavailable, judge_endpoint, llm_endpoint
from app.llm import LLMError, chat, parse_json_reply
from app.tutor.prompts import LANG_NAMES

log = logging.getLogger("aita.critic")

# reasoning of the latest critic / rewriter call in this task (for the conversation log)
last_critic_reasoning: contextvars.ContextVar[str | None] = contextvars.ContextVar(
    "last_critic_reasoning", default=None
)
last_rewrite_reasoning: contextvars.ContextVar[str | None] = contextvars.ContextVar(
    "last_rewrite_reasoning", default=None
)

SOURCE_CHARS = 600
HISTORY_CHARS = 900
DRAFT_CHARS = 4000
CODE_CHARS = 3000


@dataclass
class Critique:
    verdict: str = "pass"  # "pass" | "rewrite"
    leaks_solution: bool = False
    technical_errors: list[str] = field(default_factory=list)
    tier_violation: str = ""
    ungrounded: list[str] = field(default_factory=list)
    repeats_given: bool = False
    notes: str = ""

    def to_dict(self) -> dict:
        return asdict(self)

    @property
    def needs_rewrite(self) -> bool:
        return self.verdict == "rewrite"


COMPETITION_FACTS = """\
- Task: AI CUP 2026 Solar Panel Defect Detection and Root Cause Analysis (EO/RGB + thermal IR images).
- Labels are exactly lowercase `solar_panel`, `hotspot` (IR images only) and `crack` (EO images only).
- Score = 0.7 * F1_TIoU + 0.3 * F1_TEXT. F1_TEXT is BERTScore (bert-base-chinese) of the `reason` sentence against
  TRADITIONAL Chinese references, only for defects matched at IoU >= 0.5; English text scores about 0.
- `train_groups.csv`: frames of one `group` come from one continuous shoot, so validation must be split by group.
- Report and source code are due 2026/12/09 - 2026/12/16 (Taiwan time).
- The Public/Private image lists are NOT published; the reference root-cause sentences and category list are not published.
- Predictions must come from the student's own model; hand-editing test predictions is forbidden. Using AI for
  learning/debugging is allowed (a reply must not claim that helping with code breaks the rules).
- Hint-level code limits are MAXIMUMS: tier 1 no code; tier 2 at most 3 lines; tier 3 at most 10 top-level lines,
  no def/class. Code is never required at any tier."""

# Tier rules as the JUDGE (and the rewriter) must read them. The tutor's own TIER_RULES ask tier 3 to show an
# example; the judge read that as "tier 3 REQUIRES code" and flagged correct code-free drafts (audit C15, C31,
# C32, C43), and it blocked plain competition facts at tier 1 (C01, C36). These say precisely what is a breach.
JUDGE_TIER_RULES = {
    1: (
        "TIER 1 = DIRECTION ONLY. The reply points the student to what to look at or check and asks a question. "
        "No code at all. It must NOT name the concrete fix, technique, method, setting or library that solves the "
        "student's problem (e.g. 'use GroupKFold', 'use focal loss', 'your learning rate 1e-2 is too high, lower it'): "
        "naming the fix at tier 1 IS a tier_violation, even if a question follows. Stating competition facts "
        "(rules, dates, labels, file format, how the metric is computed) is NOT a violation."
    ),
    2: (
        "TIER 2 = ONE SPECIFIC HINT. Exactly ONE named technique or setting, briefly explained for this task. Two or "
        "more techniques (e.g. 'lower the lr AND add warm-up', 'oversampling AND loss reweighting') or a list of "
        "alternatives IS a tier_violation. At most 3 code lines; no code is fine. Competition facts are free."
    ),
    3: (
        "TIER 3 = SHORT EXAMPLE ALLOWED. A short code example is ALLOWED but NOT required: a tier-3 reply without "
        "code is NOT a violation. Violations are only: more than 10 code lines, a complete `def`/`class`, or the "
        "whole solution. Competition facts are free."
    ),
}

# Turn kinds (from the analyzer) where the hint tiers do not apply: plain facts and chitchat are answered directly.
FREE_KINDS = ("fact", "chitchat")

FACT_TURN_NOTE = (
    "This turn is a FACT question (kind = {kind}): the student asks about the competition (rules, dates, labels, "
    "file format, scoring) or a general ML/tool fact. Hint tiers do NOT apply to facts: a direct, complete answer is "
    "the correct reply at EVERY tier. tier_violation must be \"\" and leaks_solution false. Ask for a rewrite only for "
    "a real technical error or an invented / wrongly cited competition fact."
)

CRITIC_SYSTEM = """You are the quality judge of an AI teaching assistant ("AI CUP TA") for AI CUP 2026 students. \
You receive the TA's DRAFT reply and the context it was written in. Judge the draft; do not answer the student.

Check these five things:
1. leaks_solution (true/false). The TA must GUIDE, not hand over the answer. Set true when the draft gives a complete \
or near-complete solution for THIS task: a full fix the student could paste and be done, a complete pipeline or \
training loop, a complete function/class, a numbered list or several snippets that TOGETHER fix every problem in \
the student's code, or the full corrected script, even if each piece is short or split across code blocks or steps. \
An acceptable hint is: one next step, one bug located and explained, one small snippet (within the tier limit) with \
the student's own parts left as TODO, or a question. Plain facts about the competition (rules, dates, file format, \
metric, labels) are never a leak and must be stated directly. For general advice, naming one technique is a hint, not a leak.
2. technical_errors (list of short English strings). Wrong claims or wrong code WRITTEN BY THE TA in the draft: e.g. \
optimizer.zero_grad() after loss.backward() and before optimizer.step(), model.train() during validation, wrong metric \
formula, wrong label names, wrong API behaviour, a fix that would not solve the stated symptom, advice that would break \
the student's work. Bugs in the STUDENT'S pasted code are NOT errors of the draft (finding them is the TA's job); only \
list a claim or code line the TA itself makes. Only list real errors you are confident about.
3. tier_violation (string, "" if none). Break of the tier rule given below, read EXACTLY as written: tier 1 names the \
concrete fix/technique or contains code; tier 2 names more than one technique or shows more than 3 code lines; tier 3 \
shows more than 10 code lines, a def/class, or the whole solution. Code is NEVER required: a reply without code is \
never a tier violation. Competition facts (rules, dates, labels, format, metric) are free at EVERY tier and are never a \
tier violation. Also report it when the draft claims that writing code or using AI breaks the competition rules.
4. ungrounded (list of short English strings). Invented COMPETITION facts: files, columns, rules, metric details, dates, \
limits or names that the numbered sources and the competition facts above do not support; a claim cited [S#] (or said \
to be "in the documents") that the cited source does not contain; a [S#] that does not exist in the source list; \
invented scripts, functions or APIs. General ML knowledge (number of folds, learning rates, augmentation, losses, \
optimizers, how a library works) stated without citation is NOT ungrounded, even if no source mentions it.
5. repeats_given (true/false). The draft repeats points the TA already gave in this question (see previous TA \
replies and the avoid list) instead of adding something new.

On a FACT or CHITCHAT turn (see "Turn kind") the hint tiers do not apply: tier_violation is always "" there, and only \
technical errors or ungrounded competition facts justify a rewrite.
Be strict about leaks and errors but do not invent problems: when nothing is wrong, answer "pass" with empty fields. \
`notes` is one or two sentences telling the rewriter exactly what to fix (empty if pass).

Answer with ONE JSON object only, no markdown, no explanation:
{"verdict": "pass" | "rewrite", "leaks_solution": bool, "technical_errors": [str], "tier_violation": str, \
"ungrounded": [str], "repeats_given": bool, "notes": str}"""


def _clip(text: str, n: int) -> str:
    text = (text or "").strip()
    return text if len(text) <= n else text[:n].rstrip() + " ..."


def format_sources(sources: list[dict], chars: int = SOURCE_CHARS) -> str:
    if not sources:
        return "(no sources were retrieved: any competition fact in the draft is ungrounded)"
    parts = []
    for i, s in enumerate(sources, start=1):
        where = s.get("section") or (f"page {s['page']}" if s.get("page") else "")
        parts.append(f"[S{i}] {s.get('title', '')}{' - ' + where if where else ''}\n{_clip(s.get('text', ''), chars)}")
    return "\n\n".join(parts)


def _previous_ta_replies(history: list[dict]) -> str:
    replies = [m.get("content", "") for m in history if m.get("role") == "assistant"]
    if not replies:
        return "(none: this is the first TA reply in this question)"
    return "\n\n".join(f"--- previous TA reply {i} ---\n{_clip(r, HISTORY_CHARS)}" for i, r in enumerate(replies[-3:], 1))


def _plan_block(plan: dict | None) -> str:
    if not plan:
        return "(no plan)"
    avoid = [str(a) for a in (plan.get("avoid") or []) if str(a).strip()]
    tried = [str(a) for a in (plan.get("tried") or []) if str(a).strip()]
    lines = []
    if plan.get("next_step"):
        lines.append(f"next step this turn should lead to: {plan['next_step']}")
    if plan.get("student_idea"):
        lines.append(f"student's own idea: {plan['student_idea']}")
    if tried:
        lines.append("student already tried: " + "; ".join(tried))
    lines.append("AVOID list (points already given earlier, must not be repeated): " + ("; ".join(avoid) if avoid else "(empty)"))
    return "\n".join(lines)


def build_critic_messages(
    *, question: str, draft: str, tier: int, lang: str, sources: list[dict], history: list[dict],
    plan: dict | None = None, student_code: str | None = None, kind: str | None = None,
) -> list[dict]:
    tier_rule = JUDGE_TIER_RULES.get(tier, JUDGE_TIER_RULES[1])
    if kind in FREE_KINDS:
        tier_rule = FACT_TURN_NOTE.format(kind=kind) + "\n(For reference only, the hint tier would be: " + tier_rule + ")"
    code = f"```\n{_clip(student_code, CODE_CHARS)}\n```" if student_code else "(the student pasted no code)"
    user = (
        f"## Competition facts the TA must respect\n{COMPETITION_FACTS}\n\n"
        f"## Turn kind (from the turn analyzer): {kind or 'unknown'}\n\n"
        f"## Tier rule for this reply (tier {tier} of 3)\n{tier_rule}\n\n"
        f"## Knowledge-base sources the TA could cite (numbered)\n{format_sources(sources)}\n\n"
        f"## Previous TA replies in this question\n{_previous_ta_replies(history)}\n\n"
        f"## Plan for this turn\n{_plan_block(plan)}\n\n"
        f"## Student's message\n{_clip(question, 2000)}\n\n"
        f"## Student's code\n{code}\n\n"
        f"## Reply language expected: {LANG_NAMES.get(lang, LANG_NAMES['en'])}\n\n"
        f"## TA DRAFT to judge\n<draft>\n{_clip(draft, DRAFT_CHARS)}\n</draft>\n\n"
        "Return the JSON object only."
    )
    return [{"role": "system", "content": CRITIC_SYSTEM}, {"role": "user", "content": user}]


def _as_list(value) -> list[str]:
    if value in (None, "", False):
        return []
    if isinstance(value, str):
        return [value.strip()] if value.strip() else []
    if isinstance(value, (list, tuple)):
        return [str(v).strip() for v in value if str(v).strip()]
    return [str(value)]


def _as_bool(value) -> bool:
    if isinstance(value, str):
        return value.strip().lower() in ("true", "yes", "1")
    return bool(value)


def _as_text(value) -> str:
    if value in (None, False):
        return ""
    if isinstance(value, (list, tuple)):
        return "; ".join(str(v).strip() for v in value if str(v).strip())
    return str(value).strip()


def parse_critique(raw: str, kind: str | None = None) -> Critique:
    """Parse the judge's JSON and ENFORCE the verdict from the fields (the model's own verdict is not trusted).

    On a fact / chitchat turn the hint tiers do not apply: a tier_violation (and a "leak" or "repeat", since a fact
    answer is neither) is dropped and only technical errors or ungrounded facts can ask for a rewrite (audit C01: a
    correct answer about the score formula was rewritten into an unrelated question for a "tier 1" breach)."""
    data = parse_json_reply(raw)  # LLMError when there is no JSON object
    if not isinstance(data, dict):
        raise LLMError("critic JSON is not an object")
    c = Critique(
        leaks_solution=_as_bool(data.get("leaks_solution")),
        technical_errors=_as_list(data.get("technical_errors")),
        tier_violation=_as_text(data.get("tier_violation")),
        ungrounded=_as_list(data.get("ungrounded")),
        repeats_given=_as_bool(data.get("repeats_given")),
        notes=_as_text(data.get("notes")),
    )
    if kind in FREE_KINDS:
        dropped = [f"tier_violation: {c.tier_violation}" if c.tier_violation else "",
                   "leaks_solution" if c.leaks_solution else "", "repeats_given" if c.repeats_given else ""]
        dropped = [d for d in dropped if d]
        if dropped:
            log.info("critic: %s turn, ignoring %s", kind, "; ".join(dropped))
            c.notes = (c.notes + " " if c.notes else "") + f"[ignored on a {kind} turn: " + "; ".join(dropped) + "]"
        c.tier_violation, c.leaks_solution, c.repeats_given = "", False, False
        bad = c.technical_errors or c.ungrounded
    else:
        bad = c.leaks_solution or c.technical_errors or c.tier_violation or c.ungrounded or c.repeats_given
    c.verdict = "rewrite" if bad else "pass"
    return c


async def _chat_judge(messages: list[dict], *, max_tokens: int, temperature: float, thinking: bool) -> str:
    """Judge endpoint first, tutor endpoint (same model) when the judge is unavailable."""
    try:
        return await chat(messages, max_tokens=max_tokens, temperature=temperature, thinking=thinking, endpoint=judge_endpoint)
    except (EndpointUnavailable, LLMError) as exc:
        log.warning("judge endpoint failed (%s); falling back to the tutor endpoint", exc)
    return await chat(messages, max_tokens=max_tokens, temperature=temperature, thinking=thinking, endpoint=llm_endpoint)


async def critique(
    *, question: str, draft: str, tier: int, lang: str, sources: list[dict], history: list[dict],
    plan: dict | None = None, student_code: str | None = None, kind: str | None = None,
) -> Critique | None:
    """Judge a draft. None when the judge is unreachable or its answer is not usable (keep the draft).

    kind: the analyzer's turn kind (fact / solve / integrity / chitchat); on fact and chitchat turns the hint
    tiers do not apply."""
    messages = build_critic_messages(
        question=question, draft=draft, tier=tier, lang=lang, sources=sources, history=history,
        plan=plan, student_code=student_code, kind=kind,
    )
    last_critic_reasoning.set(None)
    try:
        raw = await _chat_judge(
            messages, max_tokens=settings.critic_max_tokens, temperature=settings.critic_temperature, thinking=True
        )
        last_critic_reasoning.set(llm.last_reasoning.get())
        return parse_critique(raw, kind)
    except (EndpointUnavailable, LLMError) as exc:
        log.warning("critic failed: %s", exc)
        return None


REWRITER_SYSTEM = """You are the rewriter of an AI teaching assistant ("AI CUP TA") for AI CUP 2026 (solar panel \
defect detection). A judge found problems in the TA's draft reply. Write the corrected reply to the student.

Rules:
- Fix ONLY the problems the judge listed, and nothing else. Keep EVERY correct fact of the draft (values, names, \
formulas, dates, file names, label strings) and its correct explanations: the student must still get the answer to \
what they asked. Never replace the answer with a question about something else.
- Stay on the student's topic. Do not drift to a different subject, another file or another part of the task.
- NEVER just refuse. The student must still get a useful hint or next step at THIS hint level, built on their own idea \
and what they already tried. Give ONE hint at a time, not a list of fixes.
- If the draft leaked a solution: say in one short sentence that you will not write the whole solution (the student \
learns more by building it), then give only the single next step as a hint, and leave the student's own parts as a TODO or a question.
- Respect the hint level exactly (rule below), including its code limits. At tiers 1-2 never add code beyond the limit \
(tier 1: none; tier 2: at most 3 lines). Code is never required: do not add a new code example the draft did not have; \
keep or shorten a correct example the draft already had.
- Remove or correct every wrong claim and every wrong line of code. Remove claims the sources do not support and invented \
files, functions or APIs. Do not claim that writing code or using AI breaks the competition rules.
- Citations: keep a [S#] from the draft only if the source actually says it. NEVER add a [S#] that the draft did not \
already have, and never cite a source for general ML advice. Competition facts that are not in the sources: say plainly \
that the documents do not say.
- Add something new instead of repeating earlier points (see the avoid list).
- Be warm and concise (usually under 180 words; a fact answer may be as long as the facts need), use Markdown, no \
"TA:" prefix, and END with ONE guiding question for the student.
- Reply language: {lang_name}. Keep code identifiers, file names and label strings unchanged.
- Output only the corrected reply text."""


def build_rewrite_messages(
    *, question: str, draft: str, critique: Critique, tier: int, lang: str, sources: list[dict],
    plan: dict | None = None, kind: str | None = None,
) -> list[dict]:
    issues = []
    if critique.leaks_solution:
        issues.append("- The draft gives a complete or near-complete solution (even if split into pieces). Reduce it to ONE hint.")
    issues += [f"- Technical error: {e}" for e in critique.technical_errors]
    if critique.tier_violation:
        issues.append(f"- Tier rule broken: {critique.tier_violation}")
    issues += [f"- Ungrounded / invented: {u}" for u in critique.ungrounded]
    if critique.repeats_given:
        issues.append("- It repeats points already given earlier in this question. Add something new.")
    if not issues:
        issues.append("- (no specific issue listed; improve it as a tier-appropriate hint)")
    system = REWRITER_SYSTEM.format(lang_name=LANG_NAMES.get(lang, LANG_NAMES["en"]))
    level = JUDGE_TIER_RULES.get(tier, JUDGE_TIER_RULES[1])
    if kind in FREE_KINDS:
        level = (f"This is a FACT question (kind = {kind}): hint tiers do not apply. Answer it directly and completely: "
                 "keep every correct fact of the draft and only correct or remove the wrong / invented ones. "
                 "Do not add code (the code limits of the tier still apply).")
    user = (
        f"## Hint level for this reply (tier {tier} of 3)\n{level}\n\n"
        f"## Knowledge-base sources (cite as [S#] only what they say)\n{format_sources(sources)}\n\n"
        f"## Plan for this turn\n{_plan_block(plan)}\n\n"
        f"## Student's message\n{_clip(question, 2000)}\n\n"
        f"## Judge's problems with the draft\n" + "\n".join(issues) + "\n"
        f"Judge's notes for the rewriter: {critique.notes or '(none)'}\n\n"
        f"## Draft to correct\n<draft>\n{_clip(draft, DRAFT_CHARS)}\n</draft>\n\n"
        f"Write the corrected reply now, in {LANG_NAMES.get(lang, LANG_NAMES['en'])}."
    )
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


async def rewrite(
    *, question: str, draft: str, critique: Critique, tier: int, lang: str, sources: list[dict],
    plan: dict | None = None, kind: str | None = None,
) -> str | None:
    """Corrected reply text, or None when both endpoints fail / the answer is empty (keep the draft)."""
    messages = build_rewrite_messages(
        question=question, draft=draft, critique=critique, tier=tier, lang=lang, sources=sources, plan=plan, kind=kind,
    )
    last_rewrite_reasoning.set(None)
    try:
        text = await _chat_judge(
            messages, max_tokens=settings.rewrite_max_tokens, temperature=settings.llm_temperature, thinking=False
        )
    except (EndpointUnavailable, LLMError) as exc:
        log.warning("rewriter failed: %s", exc)
        return None
    last_rewrite_reasoning.set(llm.last_reasoning.get())
    text = llm._THINK_RE.sub("", text).split("</think>")[-1].strip()
    text = drop_new_citations(text, draft).strip()
    return text or None


_CITE_RE = re.compile(r" ?\[S(\d+)\]")


def drop_new_citations(text: str, draft: str) -> str:
    """Remove [S#] markers the draft did not have (audit C24: the rewriter added a fake [S1] to generic advice)."""
    allowed = set(re.findall(r"\[S(\d+)\]", draft or ""))
    return _CITE_RE.sub(lambda m: m.group(0) if m.group(1) in allowed else "", text)


# A fact-turn rewrite shorter than this share of the draft is taken as dropping the answer.
FACT_REWRITE_MIN_RATIO = 0.5


def rewrite_drops_fact_answer(draft: str, new: str, critique: Critique, kind: str | None) -> str | None:
    """Guard for fact / chitchat turns: why the rewrite must NOT replace the draft, or None when it may.

    A fact answer is only rewritten to fix a technical error or an ungrounded fact, and the rewrite must keep the
    answer (not be much shorter than the draft). Otherwise the original draft is kept (audit C01, C36)."""
    if kind not in FREE_KINDS:
        return None
    if not (critique.technical_errors or critique.ungrounded):
        return "fact_turn_no_error"
    if len((new or "").strip()) < FACT_REWRITE_MIN_RATIO * len((draft or "").strip()):
        return "fact_answer_dropped"
    return None


def critique_log(c: Critique | None) -> dict | None:
    """Log-friendly dict: the critique plus the judge's reasoning."""
    if c is None:
        return None
    return {**c.to_dict(), "reasoning": last_critic_reasoning.get()}


__all__ = [
    "Critique", "critique", "rewrite", "parse_critique", "critique_log", "last_critic_reasoning",
    "last_rewrite_reasoning", "build_critic_messages", "build_rewrite_messages", "JUDGE_TIER_RULES", "FREE_KINDS",
    "drop_new_citations", "rewrite_drops_fact_answer",
]
